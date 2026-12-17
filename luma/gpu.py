"""Optional OpenGL compute-shader path tracer used by ``Device.raytrace``."""

from __future__ import annotations

from array import array

_SHADER = r'''#version 430
layout(local_size_x=8, local_size_y=8) in;
layout(rgba8, binding=0) writeonly uniform image2D output_image;
uniform ivec2 image_size;
uniform int sample_count;
uniform int bounce_count;
uniform uint seed;

const float PI=3.14159265359;
const vec3 LIGHT=vec3(0.0,3.985,3.05);
const vec3 EMIT=vec3(34.0,32.64,29.92);
uint hash(inout uint s) { s^=s>>16; s*=0x7feb352du; s^=s>>15; s*=0x846ca68bu; s^=s>>16; return s; }
float rnd(inout uint s) { return float(hash(s))/4294967296.0; }
struct Hit { float t; vec3 p; vec3 n; vec3 color; int mat; bool lamp; };
void offer(inout Hit h, vec3 o, vec3 d, float t, vec3 n, vec3 c, int m, bool lamp) {
    if(t>0.0005 && t<h.t) { h.t=t; h.p=o+d*t; h.n=n; h.color=c; h.mat=m; h.lamp=lamp; }
}
Hit intersect(vec3 o, vec3 d) {
    Hit h; h.t=1e20; h.lamp=false;
    float t; vec3 p;
    if(abs(d.y)>1e-8) {
        t=-o.y/d.y; p=o+d*t; if(abs(p.x)<2.0 && p.z>0.0 && p.z<6.0) offer(h,o,d,t,vec3(0,1,0),vec3(.72,.70,.64),0,false);
        t=(4.0-o.y)/d.y; p=o+d*t;
        if(abs(p.x)<2.0 && p.z>0.0 && p.z<6.0) {
            bool lamp=abs(p.x-LIGHT.x)<.82 && abs(p.z-LIGHT.z)<.72;
            offer(h,o,d,t,vec3(0,-1,0),vec3(.72,.70,.64),0,lamp);
        }
    }
    if(abs(d.z)>1e-8) { t=(6.0-o.z)/d.z; p=o+d*t; if(abs(p.x)<2.0 && p.y>0.0 && p.y<4.0) offer(h,o,d,t,vec3(0,0,-1),vec3(.72,.70,.64),0,false); }
    if(abs(d.x)>1e-8) {
        t=(-2.0-o.x)/d.x; p=o+d*t; if(p.y>0.0 && p.y<4.0 && p.z>0.0 && p.z<6.0) offer(h,o,d,t,vec3(1,0,0),vec3(.78,.12,.075),1,false);
        t=(2.0-o.x)/d.x; p=o+d*t; if(p.y>0.0 && p.y<4.0 && p.z>0.0 && p.z<6.0) offer(h,o,d,t,vec3(-1,0,0),vec3(.12,.28,.62),2,false);
    }
    vec3 centers[2]=vec3[2](vec3(-.78,.72,2.75),vec3(.76,.92,3.95));
    float radii[2]=float[2](.72,.92);
    for(int i=0;i<2;i++) {
        vec3 oc=o-centers[i]; float b=dot(oc,d), c=dot(oc,oc)-radii[i]*radii[i], disc=b*b-c;
        if(disc>=0.0) { t=-b-sqrt(disc); if(t<=.0005)t=-b+sqrt(disc); if(t>0.0005 && t<h.t) { p=o+d*t; offer(h,o,d,t,normalize(p-centers[i]),i==0?vec3(.78,.12,.075):vec3(.91,.72,.40),i==0?1:3,false); } }
    }
    return h;
}
vec3 cosine_dir(vec3 n, inout uint s) {
    float u=rnd(s), a=2.0*PI*rnd(s), r=sqrt(u);
    vec3 helper=abs(n.y)<.95?vec3(0,1,0):vec3(1,0,0);
    vec3 tangent=normalize(cross(helper,n)), bitangent=cross(n,tangent);
    return normalize(tangent*(r*cos(a))+bitangent*(r*sin(a))+n*sqrt(1.0-u));
}
bool shadowed(vec3 p, vec3 wi, float dist) { Hit h=intersect(p+wi*.001,wi); return h.t<dist-.002; }
vec3 trace_path(vec3 o, vec3 d, inout uint s) {
    vec3 throughput=vec3(1), result=vec3(0);
    for(int depth=0;depth<=bounce_count;depth++) {
        Hit h=intersect(o,d);
        if(h.t>1e19) { result+=throughput*vec3(.015,.02,.035); break; }
        if(h.lamp) { result+=throughput*EMIT; break; }
        for(int j=0;j<3;j++) {
            vec3 lp=LIGHT+vec3((2.0*rnd(s)-1.0)*.82,0,(2.0*rnd(s)-1.0)*.72);
            vec3 delta=lp-h.p; float d2=dot(delta,delta), dist=sqrt(d2); vec3 wi=delta/dist;
            float cs=max(dot(h.n,wi),0.0);
            if(cs>0.0 && !shadowed(h.p+h.n*.001,wi,dist)) {
                float f=cs*max(-wi.y,0.0)*(4.0*.82*.72)/(PI*d2*3.0);
                result+=throughput*h.color*EMIT*f;
            }
        }
        if(depth==bounce_count) break;
        if(h.mat==3) { vec3 reflected=normalize(reflect(d,h.n)); d=normalize(reflected+cosine_dir(reflected,s)*.055); }
        else d=cosine_dir(h.n,s);
        throughput*=h.color; o=h.p+h.n*.001;
    }
    return result;
}
float aces(float x) { return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.0,1.0); }
void main() {
    ivec2 px=ivec2(gl_GlobalInvocationID.xy); if(any(greaterThanEqual(px,image_size))) return;
    uint state=seed^uint(px.x*1973+px.y*9277+89173); vec3 camera=vec3(0,1.98,-6.2);
    vec3 forward=normalize(vec3(0,1.9,3.0)-camera), right=normalize(vec3(forward.z,0,-forward.x));
    vec3 up=cross(forward,right); float aspect=float(image_size.x)/float(image_size.y), scale=.57735026919;
    vec3 sum=vec3(0);
    for(int i=0;i<sample_count;i++) {
        float u=(2.0*((float(px.x)+rnd(state))/float(image_size.x))-1.0)*aspect*scale;
        float v=(1.0-2.0*((float(px.y)+rnd(state))/float(image_size.y)))*scale;
        vec3 d=normalize(forward+right*u+up*v); sum+=trace_path(camera,d,state);
    }
    vec3 c=pow(vec3(aces(sum.r/float(sample_count)),aces(sum.g/float(sample_count)),aces(sum.b/float(sample_count))),vec3(1.0/2.2));
    imageStore(output_image,ivec2(px.x,image_size.y-1-px.y),vec4(c,1.0));
}
'''


def render(pixels: array, width: int, height: int, samples: int, bounces: int, seed: int) -> None:
    """Run the path tracer on an OpenGL 4.3 compute-capable GPU."""
    try:
        import moderngl
    except ImportError as exc:
        raise RuntimeError("GPU rendering needs the optional dependency. Install with: python -m pip install 'luma-graphics[gpu]'") from exc

    ctx = None
    texture = shader = None
    try:
        ctx = moderngl.create_standalone_context(require=430)
        shader = ctx.compute_shader(_SHADER)
        texture = ctx.texture((width, height), 4, dtype="f1")
        texture.bind_to_image(0, read=False, write=True)
        shader["image_size"].value = (width, height)
        shader["sample_count"].value = samples
        shader["bounce_count"].value = bounces
        shader["seed"].value = seed & 0xFFFFFFFF
        shader.run((width + 7) // 8, (height + 7) // 8, 1)
        ctx.memory_barrier()
        raw = texture.read(alignment=1)
        stride = width * 4
        for y in range(height):
            row = raw[y * stride:(y + 1) * stride]
            dest = (height - 1 - y) * width
            for x in range(width):
                r, g, b, _a = row[x * 4:x * 4 + 4]
                pixels[dest + x] = r | (g << 8) | (b << 16) | 0xFF000000
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"GPU rendering failed: {exc}. Check that an OpenGL 4.3 GPU driver is available.") from exc
    finally:
        if texture is not None:
            texture.release()
        if shader is not None:
            shader.release()
        if ctx is not None:
            ctx.release()
