"""Command-line interface for texture forensics baker."""

import argparse
import json
import sys
from pathlib import Path
import numpy as np
import cv2
import trimesh

from .baker import TextureBaker


def load_cameras(camera_file):
    """Load camera parameters from JSON file."""
    with open(camera_file, 'r') as f:
        cameras_data = json.load(f)
    
    cameras = []
    for cam in cameras_data:
        cameras.append({
            'K': np.array(cam['K']),
            'R': np.array(cam['R']),
            't': np.array(cam['t']),
        })
    
    return cameras


def load_images(image_dir, image_pattern='*.png'):
    """Load all images from directory."""
    image_dir = Path(image_dir)
    image_files = sorted(image_dir.glob(image_pattern))
    
    if not image_files:
        raise ValueError(f"No images found in {image_dir} matching {image_pattern}")
    
    images = []
    for img_file in image_files:
        img = cv2.imread(str(img_file))
        if img is None:
            raise ValueError(f"Failed to load image: {img_file}")
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        images.append(img)
    
    return images


def save_outputs(output_dir, results):
    """Save all output files."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Save albedo
    albedo_bgr = cv2.cvtColor(results['albedo'], cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(output_dir / 'albedo.png'), albedo_bgr)
    
    # Save viewcount (visualize as heatmap)
    viewcount_vis = results['viewcount'].astype(np.float32)
    if viewcount_vis.max() > 0:
        viewcount_vis = (viewcount_vis / viewcount_vis.max() * 255).astype(np.uint8)
    else:
        viewcount_vis = viewcount_vis.astype(np.uint8)
    viewcount_color = cv2.applyColorMap(viewcount_vis, cv2.COLORMAP_JET)
    cv2.imwrite(str(output_dir / 'viewcount.png'), viewcount_color)
    
    # Save grazing (visualize as heatmap)
    grazing_vis = (results['grazing'] * 255).astype(np.uint8)
    grazing_color = cv2.applyColorMap(grazing_vis, cv2.COLORMAP_HOT)
    cv2.imwrite(str(output_dir / 'grazing.png'), grazing_color)
    
    # Save variance (visualize as heatmap)
    variance_vis = results['variance'].astype(np.float32)
    if variance_vis.max() > 0:
        variance_vis = (variance_vis / variance_vis.max() * 255).astype(np.uint8)
    else:
        variance_vis = variance_vis.astype(np.uint8)
    variance_color = cv2.applyColorMap(variance_vis, cv2.COLORMAP_VIRIDIS)
    cv2.imwrite(str(output_dir / 'variance.png'), variance_color)
    
    # Save winner (visualize camera indices)
    winner_vis = results['winner'].copy()
    winner_vis = np.where(winner_vis >= 0, winner_vis, 0).astype(np.float32)
    if winner_vis.max() > 0:
        winner_vis = (winner_vis / winner_vis.max() * 255).astype(np.uint8)
    else:
        winner_vis = winner_vis.astype(np.uint8)
    winner_color = cv2.applyColorMap(winner_vis, cv2.COLORMAP_RAINBOW)
    cv2.imwrite(str(output_dir / 'winner.png'), winner_color)
    
    # Save report JSON
    with open(output_dir / 'report.json', 'w') as f:
        json.dump(results['report'], f, indent=2)
    
    print(f"Outputs saved to {output_dir}")
    print(f"  - albedo.png")
    print(f"  - viewcount.png (diagnostic: view coverage)")
    print(f"  - grazing.png (diagnostic: grazing angles)")
    print(f"  - variance.png (diagnostic: color variance)")
    print(f"  - winner.png (diagnostic: winning camera per texel)")
    print(f"  - report.json (diagnostic statistics)")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Texture Forensics Baker - Diagnostic multi-view texture baking'
    )
    parser.add_argument('mesh', help='Path to mesh file (OBJ, PLY, etc.)')
    parser.add_argument('images', help='Directory containing input images')
    parser.add_argument('cameras', help='Path to camera parameters JSON file')
    parser.add_argument('output', help='Output directory for results')
    parser.add_argument('--texture-size', type=int, default=512,
                       help='Texture resolution (default: 512)')
    parser.add_argument('--image-pattern', default='*.png',
                       help='Pattern for image files (default: *.png)')
    
    args = parser.parse_args()
    
    try:
        # Load inputs
        print(f"Loading mesh: {args.mesh}")
        mesh = trimesh.load(args.mesh)
        
        print(f"Loading images from: {args.images}")
        images = load_images(args.images, args.image_pattern)
        print(f"  Loaded {len(images)} images")
        
        print(f"Loading cameras: {args.cameras}")
        cameras = load_cameras(args.cameras)
        print(f"  Loaded {len(cameras)} cameras")
        
        if len(images) != len(cameras):
            print(f"Warning: Number of images ({len(images)}) != number of cameras ({len(cameras)})")
        
        # Bake
        print(f"Baking texture (size: {args.texture_size}x{args.texture_size})...")
        baker = TextureBaker(mesh, images, cameras, texture_size=args.texture_size)
        results = baker.bake()
        
        # Print report summary
        print("\nDiagnostic Report:")
        print(f"  Coverage: {results['report']['coverage']['coverage_ratio']:.1%} "
              f"({results['report']['coverage']['covered_texels']} / "
              f"{results['report']['coverage']['total_texels']} texels)")
        print(f"  Viewcount: min={results['report']['viewcount']['min']}, "
              f"max={results['report']['viewcount']['max']}, "
              f"mean={results['report']['viewcount']['mean']:.1f}")
        print(f"  Grazing: max={results['report']['grazing']['max_angle_deg']:.1f}°, "
              f"mean={results['report']['grazing']['mean_angle_deg']:.1f}°")
        print(f"  Variance: max={results['report']['variance']['max']:.1f}, "
              f"mean={results['report']['variance']['mean']:.1f}")
        
        # Save outputs
        save_outputs(args.output, results)
        
        print("\nSuccess! The product is the diagnostic report (coverage/quality maps + JSON).")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
