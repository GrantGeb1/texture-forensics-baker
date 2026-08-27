# Texture Forensics - Unreal Engine Visualization Sample

Blueprint-only Unreal Engine 5.8.1 sample project for visualizing Texture Forensics Baker CLI output maps.

## Requirements

- **Unreal Engine 5.8.1** (install via Epic Games Launcher)
  - **Important:** Must be 5.8.1 specifically, not 5.4, 5.5, 5.6, or generic 5.8
- No C++ toolchain required (Blueprint-only project)
- No Visual Studio required for this sample

## Getting Started

### 1. Install Unreal Engine 5.8.1

1. Install the Epic Games Launcher
2. Go to the Unreal Engine tab
3. Install **Unreal Engine 5.8.1** specifically
4. Wait for installation to complete

### 2. Open the Project

1. Navigate to `unreal/TextureForensics/`
2. Double-click `TextureForensics.uproject`
3. If a version selection dialog appears:
   - Choose **Switch Unreal Engine version → 5.8.1**
   - Click OK
4. The project will open in Unreal Editor
5. On first open, you may be prompted to enable plugins:
   - Enable **Python Script Plugin** (required)
   - Enable **Editor Scripting Utilities** (required)
   - Enable **Interchange** (for mesh import)

### 3. First-Time Setup (Run Once)

After opening the project for the first time, run the Python setup script to create the debug material and preview level:

#### Option A: Output Log Command (Recommended)
1. Open **Window → Developer Tools → Output Log**
2. Copy and paste this command into the console at the bottom:
   ```python
   py "exec(open(r'Content/Python/setup_forensics.py').read())"
   ```
3. Press Enter
4. Watch the Output Log for progress messages

#### Option B: File Menu
1. Go to **File → Execute Python Script**
2. Navigate to `Content/Python/setup_forensics.py`
3. Click **Execute**

The script will:
- Import the five placeholder textures from `Content/Forensics/Incoming/`
- Create `M_ForensicsDebug` material (you'll need to complete the material graph manually)
- Create `MI_ForensicsDebug` material instance
- Create `L_ForensicsPreview` level with a cube using the debug material

### 4. Complete the Material Setup

The Python script creates the material foundation, but you need to connect the texture samples in the Material Editor:

1. In Content Browser, navigate to **Content/Forensics/Materials/**
2. Double-click **M_ForensicsDebug** to open Material Editor
3. Add the following nodes:
   - **Scalar Parameter** named `ViewMode` (default value: 0)
   - **Texture Sample** nodes for each forensics map:
     - `T_Albedo`
     - `T_Viewcount`
     - `T_Grazing`
     - `T_Variance`
     - `T_Winner`
4. Create a switch/lerp chain based on `ViewMode`:
   - 0 → Albedo (light gray placeholder)
   - 1 → Viewcount (green heatmap)
   - 2 → Grazing (yellow heatmap)
   - 3 → Variance (red heatmap)
   - 4 → Winner (blue ID map)
   - 5 → PBR Proxy (Albedo → Base Color, Variance → Roughness, switch to Lit shading)
5. Connect the result to **Emissive Color** (keep Unlit for views 0-4)
6. For view mode 5 (PBR proxy), you can switch shading model to Default Lit and use Base Color + Roughness pins
7. Click **Apply** and **Save**

#### Simplified Approach
Use a **Custom** node with this expression to quickly switch views:
```hlsl
float mode = ViewMode;
float3 albedo = Texture2DSample(T_Albedo, T_AlbedoSampler, UV).rgb;
float3 viewcount = Texture2DSample(T_Viewcount, T_ViewcountSampler, UV).rgb;
float3 grazing = Texture2DSample(T_Grazing, T_GrazingSampler, UV).rgb;
float3 variance = Texture2DSample(T_Variance, T_VarianceSampler, UV).rgb;
float3 winner = Texture2DSample(T_Winner, T_WinnerSampler, UV).rgb;

if (mode < 0.5) return albedo;
else if (mode < 1.5) return viewcount;
else if (mode < 2.5) return grazing;
else if (mode < 3.5) return variance;
else return winner;
```

### 5. View the Preview

1. In Content Browser, navigate to **Content/Forensics/**
2. Double-click **L_ForensicsPreview** to open the preview level
3. You should see a cube in the viewport with the debug material applied
4. Select the cube static mesh actor
5. In the **Details** panel, find the material section
6. The material instance **MI_ForensicsDebug** should be applied

### 6. Switch View Modes

To change which forensics map is displayed:

1. Select the cube actor in the level (or any actor using the debug material)
2. In the **Details** panel, scroll to **Materials** section
3. Click the material instance **MI_ForensicsDebug**
4. In the **Details** panel, find **Scalar Parameter Values**
5. Adjust **ViewMode**:
   - `0` = Albedo (light gray)
   - `1` = Viewcount (green)
   - `2` = Grazing (yellow)
   - `3` = Variance (red)
   - `4` = Winner (blue)
   - `5` = PBR Proxy (if implemented)
6. The viewport updates immediately (no recompile needed - dynamic material instance)

## Using Real CLI Output

The project includes placeholder PNGs with distinct colors. To visualize real Texture Forensics Baker output:

### 1. Run the Baker CLI

From your Python environment with the `texture_forensics` package installed:

```bash
texture-forensics <your_arguments> --output-dir ./forensics_output
```

This generates:
- `albedo.png`
- `viewcount.png`
- `grazing.png`
- `variance.png`
- `winner.png`
- `report.json`

### 2. Copy Maps to Unreal

Copy the five PNG files from the CLI output directory to the Unreal project:

**Windows:**
```bash
copy forensics_output\*.png unreal\TextureForensics\Content\Forensics\Incoming\
```

**Mac/Linux:**
```bash
cp forensics_output/*.png unreal/TextureForensics/Content/Forensics/Incoming/
```

### 3. Reimport in Unreal

#### Option A: Automatic Reimport
If **Content Browser** auto-refresh is enabled, the textures update automatically.

#### Option B: Manual Reimport
1. In Content Browser, navigate to **Content/Forensics/Textures/**
2. Right-click each texture (T_Albedo, T_Viewcount, etc.)
3. Select **Reimport**

#### Option C: Re-run Setup Script
Run the Python setup script again (safe to re-run):
```python
py "exec(open(r'Content/Python/setup_forensics.py').read())"
```

### 4. Verify Color Space Settings

The setup script configures textures automatically, but verify:

- **T_Albedo**: sRGB = **ON** (color texture)
- **T_Viewcount**: sRGB = **OFF** (linear heatmap data)
- **T_Grazing**: sRGB = **OFF** (linear heatmap data)
- **T_Variance**: sRGB = **OFF** (linear heatmap data)
- **T_Winner**: sRGB = **OFF** (linear ID/index data)

To check/change:
1. Double-click a texture in Content Browser
2. Look at **sRGB** checkbox in the Details panel
3. Uncheck for heatmap/data textures (viewcount, grazing, variance, winner)
4. **Save** if changed

**Why this matters:** sRGB gamma correction crushes heatmap values. Linear import preserves data fidelity for diagnostic visualization.

## Customizing the Sample

### Adding Your Own Mesh

The default setup uses a cube. To use a custom mesh:

1. Import your mesh via **Content Browser → Import**
   - Supports FBX, OBJ, USD via Interchange plugin
   - Ensure **UV0** is properly unwrapped (0-1 range)
2. Open **L_ForensicsPreview** level
3. Select the cube actor
4. In **Details** panel → **Static Mesh** section
5. Replace the cube mesh with your imported mesh
6. Adjust transform/scale as needed

### Material Customization

- **View mode switching:** Modify the `ViewMode` scalar parameter logic in `M_ForensicsDebug`
- **PBR proxy mode:** Map albedo to Base Color, variance to Roughness (saturate/remap as needed)
- **Heatmap colors:** Add color grading LUTs or gradient remapping
- **Multiple materials:** Duplicate `M_ForensicsDebug` for different visualization approaches

## Project Structure

```
TextureForensics/
├── TextureForensics.uproject    # Project file (5.8.1)
├── Config/
│   ├── DefaultEngine.ini        # Engine settings
│   └── DefaultEditor.ini        # Editor settings
├── Content/
│   ├── Python/
│   │   └── setup_forensics.py  # First-run setup script
│   └── Forensics/
│       ├── Incoming/            # Drop-in folder for CLI PNGs
│       │   ├── albedo.png      # Placeholder (light gray)
│       │   ├── viewcount.png   # Placeholder (green)
│       │   ├── grazing.png     # Placeholder (yellow)
│       │   ├── variance.png    # Placeholder (red)
│       │   └── winner.png      # Placeholder (blue)
│       ├── Textures/            # Imported textures (created by script)
│       ├── Materials/           # Debug materials (created by script)
│       └── L_ForensicsPreview.umap  # Preview level (created by script)
└── .gitignore                   # Excludes Binaries/, Intermediate/, Saved/
```

## Troubleshooting

### "Failed to open descriptor file"
- Verify Unreal Engine 5.8.1 is installed (not 5.8.0, not 5.6)
- Right-click `.uproject` → **Switch Unreal Engine version** → select 5.8.1

### "Python Script Plugin not found"
- Enable via **Edit → Plugins**
- Search for "Python Script Plugin"
- Check **Enabled**, restart editor

### "Textures appear too dark/bright"
- Check sRGB settings (see "Verify Color Space Settings" above)
- Heatmap textures must be Linear (sRGB = OFF)

### "Material shows black/pink"
- Open `M_ForensicsDebug` in Material Editor
- Verify texture samples are connected
- Verify ViewMode parameter exists and is connected
- Click **Apply** to recompile

### "Cannot find setup_forensics.py"
- Ensure `Content/Python/setup_forensics.py` exists in the project folder
- Use absolute path if relative path fails:
  ```python
  py "exec(open(r'C:/full/path/to/TextureForensics/Content/Python/setup_forensics.py').read())"
  ```

## Design Notes

- **Blueprint-only:** No C++ code, no custom plugins. All visualization is material-based.
- **Unlit debug path:** Default view modes use Unlit/Emissive so heatmaps display accurately without lighting interference.
- **Runtime switching:** ViewMode uses dynamic material instances (no shader recompile on change).
- **Idempotent setup:** Python script is safe to re-run; updates assets instead of duplicating.
- **Color space correctness:** Albedo is sRGB; heatmaps/data are Linear for accurate visualization.

## References

- [Texture Forensics Baker CLI](../README.md) - Python package documentation
- [Unreal Engine 5.8 Documentation](https://docs.unrealengine.com/5.8/)
- [Python API for Unreal](https://docs.unrealengine.com/5.8/en-US/PythonAPI/)

## Next Steps

- Experiment with different view modes and color remapping
- Import your own meshes with proper UVs
- Compare variance maps to identify problematic UV seams or view disagreements
- Use viewcount maps to diagnose coverage issues
- Analyze grazing angle maps for edge-case visibility problems

For questions or issues, see the main [Texture Forensics Baker README](../README.md).
