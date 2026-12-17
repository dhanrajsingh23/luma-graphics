#include "luma.h"
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct { double x, y, z; } V3;
typedef struct { V3 o, d; } Ray;
typedef struct { V3 c; double r; int material; } Sphere;
typedef struct { double t; V3 p, n, albedo; int material, light; } Hit;

enum { MAT_WHITE, MAT_RED, MAT_BLUE, MAT_METAL };
static const double PI = 3.14159265358979323846;
static const Sphere spheres[] = {
    {{-0.78, 0.72, 2.75}, 0.72, MAT_RED},
    {{ 0.76, 0.92, 3.95}, 0.92, MAT_METAL}
};
static const V3 light_center = {0.0, 3.985, 3.05};
static const double light_half_x = 0.82, light_half_z = 0.72, light_power = 34.0;

static V3 v(double x, double y, double z) { V3 a = {x,y,z}; return a; }
static V3 add(V3 a,V3 b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
static V3 sub(V3 a,V3 b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static V3 mul(V3 a,double s){return v(a.x*s,a.y*s,a.z*s);}
static V3 had(V3 a,V3 b){return v(a.x*b.x,a.y*b.y,a.z*b.z);}
static double dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static V3 norm(V3 a){return mul(a,1.0/sqrt(dot(a,a)));}
static V3 reflectv(V3 d,V3 n){return sub(d,mul(n,2.0*dot(d,n)));}
static double maxd(double a,double b){return a>b?a:b;}
static uint32_t mix32(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static uint32_t rng(uint32_t *s){*s=*s*1664525u+1013904223u;return *s;}
static double rnd(uint32_t *s){return (rng(s)>>8)*(1.0/16777216.0);}

static void choose_material(Hit *h, int m) {
    h->material=m;
    if(m==MAT_RED) h->albedo=v(0.78,0.12,0.075);
    else if(m==MAT_BLUE) h->albedo=v(0.12,0.28,0.62);
    else h->albedo=v(0.72,0.70,0.64);
}

static void offer(Hit *h, Ray r, double t, V3 n, int mat) {
    if(t<=0.0005 || t>=h->t) return;
    h->t=t; h->p=add(r.o,mul(r.d,t)); h->n=n; h->light=0;
    choose_material(h,mat);
    if(mat==MAT_METAL) h->albedo=v(0.91,0.72,0.40);
}

static Hit intersect(Ray r) {
    Hit h; h.t=1.0e30; h.material=MAT_WHITE; h.light=0; h.albedo=v(0.7,0.7,0.7);
    /* Cornell-style room: warm left wall, cool right wall, ceiling and floor. */
    if(fabs(r.d.y)>1e-10) {
        double t=(0.0-r.o.y)/r.d.y, x=r.o.x+t*r.d.x, z=r.o.z+t*r.d.z;
        if(x>-2&&x<2&&z>0&&z<6) offer(&h,r,t,v(0,1,0),MAT_WHITE);
        t=(4.0-r.o.y)/r.d.y; x=r.o.x+t*r.d.x; z=r.o.z+t*r.d.z;
        if(x>-2&&x<2&&z>0&&z<6&&t>0.0005&&t<h.t) {
            h.t=t; h.p=add(r.o,mul(r.d,t)); h.n=v(0,-1,0);
            h.light=fabs(h.p.x-light_center.x)<light_half_x && fabs(h.p.z-light_center.z)<light_half_z;
            h.material=MAT_WHITE; h.albedo=v(0.74,0.74,0.70);
        }
    }
    if(fabs(r.d.z)>1e-10) {
        double t=(6.0-r.o.z)/r.d.z, x=r.o.x+t*r.d.x, y=r.o.y+t*r.d.y;
        if(x>-2&&x<2&&y>0&&y<4) offer(&h,r,t,v(0,0,-1),MAT_WHITE);
    }
    if(fabs(r.d.x)>1e-10) {
        double t=(-2.0-r.o.x)/r.d.x, y=r.o.y+t*r.d.y, z=r.o.z+t*r.d.z;
        if(y>0&&y<4&&z>0&&z<6) offer(&h,r,t,v(1,0,0),MAT_RED);
        t=(2.0-r.o.x)/r.d.x; y=r.o.y+t*r.d.y; z=r.o.z+t*r.d.z;
        if(y>0&&y<4&&z>0&&z<6) offer(&h,r,t,v(-1,0,0),MAT_BLUE);
    }
    for(unsigned i=0;i<sizeof(spheres)/sizeof(spheres[0]);++i) {
        V3 oc=sub(r.o,spheres[i].c); double b=dot(oc,r.d), c=dot(oc,oc)-spheres[i].r*spheres[i].r;
        double disc=b*b-c;
        if(disc>=0) {
            double q=sqrt(disc), t=-b-q;
            if(t<=0.0005)t=-b+q;
            if(t>0.0005&&t<h.t) {
                V3 p=add(r.o,mul(r.d,t)); offer(&h,r,t,norm(sub(p,spheres[i].c)),spheres[i].material);
            }
        }
    }
    return h;
}

static int blocked(V3 p,V3 wi,double max_t) {
    Ray r={add(p,mul(wi,0.001)),wi};
    Hit h=intersect(r);
    return h.t<max_t-0.002;
}

static V3 cosine_direction(V3 n,uint32_t *seed) {
    double u=rnd(seed), a=2.0*PI*rnd(seed), rr=sqrt(u);
    V3 local=v(rr*cos(a),rr*sin(a),sqrt(1.0-u));
    V3 helper=fabs(n.y)<0.95?v(0,1,0):v(1,0,0);
    V3 tangent=norm(v(helper.y*n.z-helper.z*n.y,helper.z*n.x-helper.x*n.z,helper.x*n.y-helper.y*n.x));
    V3 bitangent=v(n.y*tangent.z-n.z*tangent.y,n.z*tangent.x-n.x*tangent.z,n.x*tangent.y-n.y*tangent.x);
    return norm(add(add(mul(tangent,local.x),mul(bitangent,local.y)),mul(n,local.z)));
}

static V3 trace(Ray ray,uint32_t *seed,int depth) {
    Hit h=intersect(ray);
    if(h.t>1e20) return v(0.015,0.02,0.035);
    if(h.light) return v(light_power,light_power*0.96,light_power*0.88);
    V3 result=v(0,0,0);
    /* Next-event estimate against a sampled point on the rectangular ceiling light. */
    for(int i=0;i<3;++i) {
        V3 lp=v(light_center.x+(2*rnd(seed)-1)*light_half_x,light_center.y,
                light_center.z+(2*rnd(seed)-1)*light_half_z);
        V3 delta=sub(lp,h.p); double d2=dot(delta,delta), dist=sqrt(d2); V3 wi=mul(delta,1.0/dist);
        double cs=maxd(0,dot(h.n,wi));
        if(cs>0&&!blocked(add(h.p,mul(h.n,0.001)),wi,dist)) {
            double cl=maxd(0,-wi.y), area=4*light_half_x*light_half_z;
            result=add(result,mul(had(h.albedo,v(light_power,light_power*0.96,light_power*0.88)),
                                  cs*cl*area/(PI*d2*3.0)));
        }
    }
    if(depth<=0) return result;
    if(h.material==MAT_METAL) {
        V3 rd=norm(reflectv(ray.d,h.n));
        /* A small roughness cone gives the metal a softly blurred reflection. */
        rd=norm(add(rd,mul(cosine_direction(rd,seed),0.055)));
        return add(result,had(h.albedo,trace((Ray){add(h.p,mul(h.n,0.001)),rd},seed,depth-1)));
    }
    V3 wi=cosine_direction(h.n,seed);
    return add(result,had(h.albedo,trace((Ray){add(h.p,mul(h.n,0.001)),wi},seed,depth-1)));
}

static double aces(double x){return fmin(1.0,fmax(0.0,(x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14)));}

int32_t lg_raytrace(LG_Device *device,int32_t spp,int32_t bounces,uint32_t seed) {
    if(!device||spp<1||spp>256||bounces<1||bounces>12)return -1;
    if(lg_begin(device)!=0)return -1;
    const int w=lg_width(device),h=lg_height(device);
    LG_Color *pixels=(LG_Color *)lg_pixels(device);
    if(!pixels||w<1||h<1){lg_end(device);return -1;}
    V3 camera=v(0,1.98,-6.2), target=v(0,1.9,3.0);
    V3 forward=norm(sub(target,camera)), right=norm(v(forward.z,0,-forward.x));
    V3 up=v(forward.y*right.z-forward.z*right.y,forward.z*right.x-forward.x*right.z,forward.x*right.y-forward.y*right.x);
    double aspect=(double)w/h, scale=tan(PI*0.5/3.0);
    for(int y=0;y<h;++y) for(int x=0;x<w;++x) {
        V3 sum=v(0,0,0);
        for(int s=0;s<spp;++s) {
            uint32_t state=mix32(seed ^ mix32((uint32_t)x+0x9e3779b9u) ^ mix32((uint32_t)y+0x85ebca6bu) ^ mix32((uint32_t)s+0xc2b2ae35u));
            double u=(2.0*((x+rnd(&state))/w)-1.0)*aspect*scale;
            double vv=(1.0-2.0*((y+rnd(&state))/h))*scale;
            V3 direction=norm(add(add(forward,mul(right,u)),mul(up,vv)));
            sum=add(sum,trace((Ray){camera,direction},&state,bounces));
        }
        V3 c=mul(sum,1.0/spp);
        unsigned r=(unsigned)(255*pow(aces(c.x),1.0/2.2));
        unsigned g=(unsigned)(255*pow(aces(c.y),1.0/2.2));
        unsigned b=(unsigned)(255*pow(aces(c.z),1.0/2.2));
        pixels[y*w+x]=LG_RGB(r,g,b);
    }
    /* Small Gaussian reconstruction filter suppresses Monte Carlo grain. */
    LG_Color *filtered=(LG_Color *)malloc((size_t)w*h*sizeof(LG_Color));
    if(filtered) {
        static const int k[3]={1,2,1};
        for(int y=0;y<h;++y) for(int x=0;x<w;++x) {
            unsigned sum[3]={0,0,0},weight=0;
            for(int dy=-1;dy<=1;++dy) for(int dx=-1;dx<=1;++dx) {
                int xx=x+dx, yy=y+dy;
                if(xx<0) xx=0;
                if(xx>=w) xx=w-1;
                if(yy<0) yy=0;
                if(yy>=h) yy=h-1;
                LG_Color p=pixels[yy*w+xx]; unsigned wt=(unsigned)(k[dx+1]*k[dy+1]);
                sum[0]+=(p&255u)*wt; sum[1]+=((p>>8)&255u)*wt; sum[2]+=((p>>16)&255u)*wt; weight+=wt;
            }
            filtered[y*w+x]=LG_RGB(sum[0]/weight,sum[1]/weight,sum[2]/weight);
        }
        for(int i=0;i<w*h;++i) pixels[i]=filtered[i];
        free(filtered);
    }
    return lg_end(device);
}
