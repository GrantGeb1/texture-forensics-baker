# texture-forensics-baker
Diagnostic multi-view texture baker: view-count, grazing, variance, and winner maps. The product is the report, not a prettier albedo.

## Output Maps

The `texture-forensics` CLI writes the following diagnostic maps to the output directory:

- **albedo.png** - Byproduct texture showing the baked albedo/color from multi-view input
- **viewcount.png** - Coverage heatmap showing how many cameras see each texel
- **grazing.png** - Worst grazing angle map (per-texel) identifying oblique/edge-case views
- **variance.png** - Per-texel disagreement map highlighting areas where input views differ
- **winner.png** - Winner camera ID map showing which input camera contributed to each texel
- **report.json** - Metadata and statistics (not visualized in-engine)

These maps are designed for diagnostic analysis, not aesthetic rendering. Use them to identify UV seams, coverage gaps, view disagreements, and visibility edge cases.

## Unreal Engine Visualization

A Blueprint-only Unreal Engine 5.8.1 sample project is included for visualizing the forensics maps in a 3D viewport with switchable views.

**See [unreal/README.md](unreal/README.md) for:**
- Installation and setup instructions (UE 5.8.1 required)
- How to run the first-time Python setup script
- Switching between albedo / viewcount / grazing / variance / winner views
- Dropping in real CLI output PNGs and reimporting
- Color space settings (sRGB vs Linear) for correct heatmap visualization
- Optional PBR debug proxy mode (variance-as-roughness)

**Quick start:**
1. Install Unreal Engine 5.8.1 via Epic Games Launcher
2. Open `unreal/TextureForensics/TextureForensics.uproject`
3. Run the Python setup script once (see unreal/README.md)
4. Switch view modes via material instance parameter in Details panel

No C++ toolchain required. Blueprint-only sample with included placeholder textures.
