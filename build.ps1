$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
gcc -O2 -Wall -Wextra -I include examples/hello.c src/luma.S -o luma-demo.exe
if ($LASTEXITCODE -ne 0) { throw "Build failed with exit code $LASTEXITCODE" }
gcc -O2 -Wall -Wextra -I include examples/raytrace.c src/raytrace.c src/luma.S -lm -o luma-raytrace.exe
if ($LASTEXITCODE -ne 0) { throw "Ray tracer build failed with exit code $LASTEXITCODE" }
Write-Host 'Built luma-demo.exe and luma-raytrace.exe'
