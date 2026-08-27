# Texture Forensics Baker

**The product is the diagnostic report (coverage/quality maps + JSON), not a prettier albedo.**

A multi-view texture baker that produces forensic diagnostics for analyzing view coverage and reconstruction quality. Use this to understand which parts of your mesh are well-observed, where grazing angles cause problems, where lighting differences create variance, and which cameras contribute most to each texel.

## Diagnostic Outputs (First-Class Products)

The baker produces six outputs per run:

### Diagnostic Maps (Primary Outputs)

1. **`viewcount.png`** - How many cameras see each texel
   - Reveals coverage gaps and redundancy
   - Hot colors = many views, cold = few views

2. **`grazing.png`** - Worst grazing angle per texel
   - Identifies problematic oblique viewing angles
   - Hot colors = grazing angles (unreliable), cold = head-on views

3. **`variance.png`** - Color variance across views per texel
   - Detects lighting inconsistencies and reconstruction artifacts
   - Hot colors = high disagreement between cameras

4. **`winner.png`** - Which camera contributed most to each texel
   - Shows spatial distribution of camera influence
   - Different colors = different cameras

5. **`report.json`** - Quantitative diagnostic statistics
   - Coverage percentage
   - Viewcount distribution (min/max/mean/median)
   - Grazing angle statistics
   - Variance statistics

### Byproduct

6. **`albedo.png`** - Reconstructed texture (byproduct of the diagnostic process)

## Installation

```bash
pip install -r requirements.txt
```

Or install in development mode:

```bash
pip install -e .
```

## Usage

### Command Line

```bash
texture-forensics <mesh> <images_dir> <cameras.json> <output_dir> [--texture-size 512]
```

**Example:**

```bash
texture-forensics mesh.obj images/ cameras.json output/ --texture-size 1024
```

**Input requirements:**

- `<mesh>`: 3D mesh with UV coordinates (OBJ, PLY, STL, etc.)
- `<images_dir>`: Directory containing input images (PNG, JPG)
- `<cameras.json>`: Camera parameters file (see format below)
- `<output_dir>`: Where to save the six diagnostic outputs

### Camera Parameters Format

`cameras.json` should contain an array of camera objects:

```json
[
  {
    "K": [[fx, 0, cx], [0, fy, cy], [0, 0, 1]],
    "R": [[r11, r12, r13], [r21, r22, r23], [r31, r32, r33]],
    "t": [tx, ty, tz]
  }
]
```

Where:
- `K`: 3×3 camera intrinsics matrix
- `R`: 3×3 rotation matrix (world to camera)
- `t`: 3×1 translation vector (world to camera)

### Python API

```python
from texture_forensics import TextureBaker
import trimesh

# Load mesh with UVs
mesh = trimesh.load('mesh.obj')

# Load images and cameras (your code here)
images = [...]  # List of numpy arrays (H, W, 3) RGB
cameras = [...]  # List of dicts with 'K', 'R', 't'

# Bake
baker = TextureBaker(mesh, images, cameras, texture_size=512)
results = baker.bake()

# Access diagnostic outputs
viewcount = results['viewcount']
grazing = results['grazing']
variance = results['variance']
winner = results['winner']
report = results['report']
albedo = results['albedo']
```

## Running Tests

```bash
pytest tests/
```

Tests use a synthetic unit cube with 8 cameras and verify:
1. Dropping 4 cameras → viewcount drops on affected faces
2. Strong lighting difference in one view → variance lights up there

Tests are deterministic and require no network or external datasets.

## What This Is NOT

This is **not** a tool for producing prettier texture bakes. If you need high-quality texture reconstruction for rendering, use a dedicated photogrammetry pipeline. This tool is for **forensic analysis** of multi-view coverage and quality.

## License

MIT License - See [LICENSE](LICENSE) file for details.
