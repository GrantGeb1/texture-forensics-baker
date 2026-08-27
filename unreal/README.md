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

After opening the project for the first time, run the Python setup script to import textures, create the debug material with fully wired graph, and generate the preview level:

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
- Create `M_ForensicsDebug` material with fully wired material graph (ViewMode switching via If nodes)
- Create `MI_ForensicsDebug` material instance with ViewMode default = 1 (viewcount)
- Create `L_ForensicsPreview` level with a cube using the debug material

### 4. View the Preview

1. In Content Browser, navigate to **Content/Forensics/**
2. Double-click **L_ForensicsPreview** to open the preview level
3. You should see a cube in the viewport with the debug material applied
4. The cube should be displaying the **viewcount** map (green placeholder) by default
5. Select the cube static mesh actor
6. In the **Details** panel, find the material section
7. The material instance **MI_ForensicsDebug** should be applied

### 5. Switch View Modes

To change which forensics map is displayed:

1. Select the cube actor in the level (or any actor using the debug material)
2. In the **Details** panel, scroll to **Materials** section
3. Find the material instance **MI_ForensicsDebug**
4. In the **Details** panel, find **Scalar Parameter Values**
5. Adjust **ViewMode**:
   - `0` = Albedo (light gray)
   - `1` = Viewcount (green) **[default - starts here]**
   - `2` = Grazing (yellow)
   - `3` = Variance (red)
   - `4` = Winner (blue)
6. The viewport updates immediately (no recompile needed - dynamic material instance)

**Note:** The material is set to Unlit shading so heatmaps display accurately without lighting interference.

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

### Inspecting the Material Graph

The setup script creates a fully wired material graph. To inspect or customize:

1. Open **Content/Forensics/Materials/M_ForensicsDebug** in Material Editor
2. You'll see:
   - `ViewMode` scalar parameter (controls which map is displayed)
   - Five texture sample parameters (Albedo, Viewcount, Grazing, Variance, Winner)
   - Chain of If nodes that switch between textures based on ViewMode thresholds
   - Output connected to Emissive Color

### Adding PBR Debug Proxy Mode (Optional)

To add a sixth mode that uses variance as roughness:

1. Open `M_ForensicsDebug` in Material Editor
2. Add an If node comparing ViewMode to 4.5
3. When ViewMode >= 4.5:
   - Switch shading model to Default Lit (or create a separate M_ForensicsPBR material)
   - Connect Albedo texture to Base Color
   - Connect Variance.r to Roughness (optionally saturate/remap)
   - Set Emissive to black
4. Connect to material properties and recompile

Alternatively, create a separate `M_ForensicsPBR` material (Default Lit) with albedo → Base Color and variance → Roughness for side-by-side comparison.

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

The material graph is fully functional out of the box. Customization ideas:

- **Additional view modes:** Add more If nodes or thresholds for new visualizations
- **Color grading:** Add gradient remapping or LUTs to heatmaps for better contrast
- **Blend modes:** Lerp between maps instead of hard switching
- **Multiple materials:** Duplicate `M_ForensicsDebug` for different visualization approaches (e.g. side-by-side comparison)
- **Custom expressions:** Replace If chain with a Custom HLSL node for more complex switching logic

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

### "Material shows only one color"
- Ensure ViewMode parameter is being changed on the material instance (MI_ForensicsDebug), not the parent material
- Try different ViewMode values (0-4) to cycle through all maps
- If all modes show the same color, reimport textures or re-run setup script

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
- **Fully wired material graph:** Python script uses MaterialEditingLibrary to create a complete material graph with If-node switching logic. No manual Material Editor work required.
- **Idempotent setup:** Python script is safe to re-run; updates assets instead of duplicating.
- **Color space correctness:** Albedo is sRGB; heatmaps/data are Linear for accurate visualization.
- **Default view:** Material instance starts on ViewMode 1 (viewcount) so the first preview is diagnostic, not aesthetic.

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
