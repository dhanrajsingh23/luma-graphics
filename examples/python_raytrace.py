from pathlib import Path
import sys

# Let the example run from a source checkout before the package is installed.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from luma import Device

with Device(160, 100) as gpu:
    gpu.raytrace(samples=64, bounces=2, seed=42)
    gpu.save("luma-python.png")
    print("Wrote luma-python.png")
