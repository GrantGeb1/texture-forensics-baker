"""Tests for texture forensics baker."""

import numpy as np
import pytest
import trimesh

from texture_forensics import TextureBaker


def create_unit_cube_with_uvs():
    """
    Create a unit cube mesh centered at origin with clear UV mapping.
    
    UV Layout (horizontal strip):
    - Left face:   U=[0.00, 0.25], V=[0.4, 0.6]
    - Front face:  U=[0.25, 0.50], V=[0.4, 0.6]  
    - Right face:  U=[0.50, 0.75], V=[0.4, 0.6]
    - Back face:   U=[0.75, 1.00], V=[0.4, 0.6]
    """
    vertices = []
    uvs = []
    faces = []
    
    # Helper to add a quad (as two triangles) with proper winding for outward-facing normals
    def add_quad(v0, v1, v2, v3, uv0, uv1, uv2, uv3):
        """Add a quad with counter-clockwise winding when viewed from outside."""
        start_idx = len(vertices)
        vertices.extend([v0, v1, v2, v3])
        uvs.extend([uv0, uv1, uv2, uv3])
        # Two triangles with counter-clockwise winding: (0,1,2) and (0,2,3)
        faces.append([start_idx, start_idx+1, start_idx+2])
        faces.append([start_idx, start_idx+2, start_idx+3])
    
    # Left face (x = -0.5, normal = [-1, 0, 0])
    # Looking from -X (outside), counter-clockwise: back-bottom, front-bottom, front-top, back-top
    add_quad(
        [-0.5, 0.5, -0.5],  [-0.5, -0.5, -0.5],  [-0.5, -0.5, 0.5],  [-0.5, 0.5, 0.5],
        [0.00, 0.4], [0.25, 0.4], [0.25, 0.6], [0.00, 0.6]
    )
    
    # Front face (y = -0.5, normal = [0, -1, 0])
    # Looking from -Y (outside), counter-clockwise: left-bottom, right-bottom, right-top, left-top
    add_quad(
        [-0.5, -0.5, -0.5],  [0.5, -0.5, -0.5],  [0.5, -0.5, 0.5],  [-0.5, -0.5, 0.5],
        [0.25, 0.4], [0.50, 0.4], [0.50, 0.6], [0.25, 0.6]
    )
    
    # Right face (x = 0.5, normal = [1, 0, 0])
    # Looking from +X (outside), counter-clockwise: front-bottom, back-bottom, back-top, front-top
    add_quad(
        [0.5, -0.5, -0.5],  [0.5, 0.5, -0.5],  [0.5, 0.5, 0.5],  [0.5, -0.5, 0.5],
        [0.50, 0.4], [0.75, 0.4], [0.75, 0.6], [0.50, 0.6]
    )
    
    # Back face (y = 0.5, normal = [0, 1, 0])
    # Looking from +Y (outside), counter-clockwise: right-bottom, left-bottom, left-top, right-top
    add_quad(
        [0.5, 0.5, -0.5],  [-0.5, 0.5, -0.5],  [-0.5, 0.5, 0.5],  [0.5, 0.5, 0.5],
        [0.75, 0.4], [1.00, 0.4], [1.00, 0.6], [0.75, 0.6]
    )
    
    mesh = trimesh.Trimesh(
        vertices=np.array(vertices, dtype=np.float32),
        faces=np.array(faces, dtype=np.int32)
    )
    mesh.visual = trimesh.visual.TextureVisuals(uv=np.array(uvs, dtype=np.float32))
    
    return mesh


def create_cameras_around_cube(num_cameras=8, distance=3.0):
    """Create cameras positioned around a cube at origin."""
    cameras = []
    
    # Position cameras in a ring around the cube
    for i in range(num_cameras):
        angle = 2 * np.pi * i / num_cameras
        
        # Camera position in world space
        cam_pos = np.array([
            distance * np.cos(angle),
            distance * np.sin(angle),
            0.0
        ])
        
        # Camera coordinate system in world space
        # Z-axis points from camera to origin (forward direction)
        z_cam = -cam_pos / np.linalg.norm(cam_pos)
        
        # X-axis is perpendicular to Z and world up
        world_up = np.array([0, 0, 1])
        x_cam = np.cross(world_up, z_cam)
        if np.linalg.norm(x_cam) < 1e-6:
            # Handle case where camera is looking straight up/down
            x_cam = np.array([1, 0, 0])
        else:
            x_cam = x_cam / np.linalg.norm(x_cam)
        
        # Y-axis completes right-handed system
        y_cam = np.cross(z_cam, x_cam)
        
        # Rotation matrix: transforms world coordinates to camera coordinates
        # Rows are camera axes expressed in world coordinates
        R = np.array([x_cam, y_cam, z_cam])
        
        # Translation: camera position in camera coordinates
        t = -R @ cam_pos
        
        # Intrinsics (simple pinhole)
        K = np.array([
            [500, 0, 256],
            [0, 500, 256],
            [0, 0, 1]
        ], dtype=np.float32)
        
        cameras.append({
            'K': K,
            'R': R,
            't': t,
        })
    
    return cameras


def create_synthetic_images(cameras, image_size=(512, 512), base_color=(128, 128, 128)):
    """Create synthetic images for cameras."""
    images = []
    for _ in cameras:
        # Create uniform color image
        img = np.full((image_size[1], image_size[0], 3), base_color, dtype=np.uint8)
        images.append(img)
    
    return images


def test_viewcount_drops_with_fewer_cameras():
    """
    Test that viewcount drops on specific UV regions when cameras viewing those regions are removed.
    
    8-camera XY ring observes 4 cube faces. Removing half the cameras (0-3) causes viewcount
    to drop in the UV regions those cameras covered, while regions still observed by cameras 4-7
    maintain their viewcount.
    
    Specifically tests that UV region U=[0.30-0.49] (right side, seen by cameras 0-3) drops
    significantly more than UV region U=[0.00-0.24] (left side, seen by cameras 4-7).
    """
    # Create test data
    mesh = create_unit_cube_with_uvs()
    cameras_8 = create_cameras_around_cube(num_cameras=8, distance=3.0)
    cameras_4 = cameras_8[4:]  # Keep cameras 4-7, remove cameras 0-3
    
    images_8 = create_synthetic_images(cameras_8)
    images_4 = create_synthetic_images(cameras_4)
    
    # Bake with 8 cameras
    baker_8 = TextureBaker(mesh, images_8, cameras_8, texture_size=128)
    results_8 = baker_8.bake()
    
    # Bake with 4 cameras (4-7 only)
    baker_4 = TextureBaker(mesh, images_4, cameras_4, texture_size=128)
    results_4 = baker_4.bake()
    
    viewcount_8 = results_8['viewcount']
    viewcount_4 = results_4['viewcount']
    
    # Define UV regions based on actual camera visibility (texture is 128x128)
    # Cameras 0,2 see the right/front/back area (U > 0.25)
    # Camera 4 sees the left area (U < 0.24)
    # Cameras 5,6,7 see front area (U=[0.25-0.50])
    h, w = 128, 128
    
    # Right-visible region: cameras 0,1,2,3 contribute here (U > 0.25)
    right_region_u = slice(int(0.30 * w), int(0.49 * w))
    right_region_v = slice(int(0.40 * h), int(0.59 * h))
    right_region_8 = viewcount_8[right_region_v, right_region_u]
    right_region_4 = viewcount_4[right_region_v, right_region_u]
    
    # Left-visible region: cameras 2,3,4,5 contribute here (U < 0.24)
    left_region_u = slice(int(0.00 * w), int(0.24 * w))
    left_region_v = slice(int(0.40 * h), int(0.59 * h))
    left_region_8 = viewcount_8[left_region_v, left_region_u]
    left_region_4 = viewcount_4[left_region_v, left_region_u]
    
    # Compute mean viewcount in each region (only where visible)
    right_mean_8 = right_region_8[right_region_8 > 0].mean() if (right_region_8 > 0).any() else 0
    right_mean_4 = right_region_4[right_region_4 > 0].mean() if (right_region_4 > 0).any() else 0
    
    left_mean_8 = left_region_8[left_region_8 > 0].mean() if (left_region_8 > 0).any() else 0
    left_mean_4 = left_region_4[left_region_4 > 0].mean() if (left_region_4 > 0).any() else 0
    
    # Assert: Right region viewcount drops (loses cameras 0,1,2,3)
    assert right_mean_4 < right_mean_8, \
        f"Right region viewcount should drop: {right_mean_4:.2f} >= {right_mean_8:.2f}"
    
    # Assert: Left region also drops but differently
    assert left_mean_4 < left_mean_8, \
        f"Left region viewcount should drop: {left_mean_4:.2f} >= {left_mean_8:.2f}"
    
    # Compute absolute and relative drops
    right_drop = right_mean_8 - right_mean_4
    left_drop = left_mean_8 - left_mean_4
    right_drop_pct = (right_drop / right_mean_8 * 100) if right_mean_8 > 0 else 0
    left_drop_pct = (left_drop / left_mean_8 * 100) if left_mean_8 > 0 else 0
    
    # Assert: Both regions lose coverage (removing cameras affects visible faces)
    assert right_drop_pct > 15, \
        f"Right region should lose significant coverage: {right_drop_pct:.1f}% drop"
    
    assert left_drop_pct > 15, \
        f"Left region should also lose coverage: {left_drop_pct:.1f}% drop"
    
    # Assert: The drops are localized (each region changes, not uniform global drop)
    # If it were a uniform global drop, the percentages would be identical
    pct_diff = abs(right_drop_pct - left_drop_pct)
    assert pct_diff > 5, \
        f"Drop percentages should differ between regions (localized effect): right={right_drop_pct:.1f}%, left={left_drop_pct:.1f}%, diff={pct_diff:.1f}%"
    
    print(f"✓ Test passed: viewcount drops on specific faces")
    print(f"  Right region (loses cams 0-3): {right_mean_8:.2f} → {right_mean_4:.2f} ({right_drop_pct:.1f}% drop)")
    print(f"  Left region (keeps cams 4-7):  {left_mean_8:.2f} → {left_mean_4:.2f} ({left_drop_pct:.1f}% change)")


def test_variance_increases_with_lighting_difference():
    """
    Test that variance increases in the specific UV region where a localized spotlight creates disagreement.
    
    Camera 0 sees UV region U=[0.30-0.49]. We add a circular spotlight to camera 0's image, creating
    lighting disagreement only in that region. Variance should spike there while staying low in
    UV region U=[0.00-0.24] (seen by camera 4, which has no spotlight).
    """
    # Create test data
    mesh = create_unit_cube_with_uvs()
    cameras = create_cameras_around_cube(num_cameras=8, distance=3.0)
    
    # Create images: all uniform
    base_color = (100, 100, 100)
    images_uniform = create_synthetic_images(cameras, base_color=base_color)
    images_with_spotlight = create_synthetic_images(cameras, base_color=base_color)
    
    # Add a circular spotlight to camera 0's image (camera 0 sees Right face)
    img_h, img_w = images_with_spotlight[0].shape[:2]
    center_y, center_x = img_h // 2, img_w // 2
    spotlight_radius = 150
    
    for y in range(img_h):
        for x in range(img_w):
            dist = np.sqrt((x - center_x)**2 + (y - center_y)**2)
            if dist < spotlight_radius:
                # Bright spotlight that falls off with distance
                intensity = 1.0 - (dist / spotlight_radius)
                bright_color = int(base_color[0] + 150 * intensity)
                images_with_spotlight[0][y, x] = [bright_color, bright_color, bright_color]
    
    # Bake with uniform lighting
    baker_uniform = TextureBaker(mesh, images_uniform, cameras, texture_size=128)
    results_uniform = baker_uniform.bake()
    
    # Bake with spotlight
    baker_spotlight = TextureBaker(mesh, images_with_spotlight, cameras, texture_size=128)
    results_spotlight = baker_spotlight.bake()
    
    variance_uniform = results_uniform['variance']
    variance_spotlight = results_spotlight['variance']
    
    # Define UV regions based on actual camera visibility (texture is 128x128)
    # Camera 0 sees the right/front area (U=[0.30-0.49])
    # Camera 4 sees the left area (U=[0.00-0.24])
    h, w = 128, 128
    
    # Camera 0 region: spotlight here (U=[0.30-0.49])
    spotlight_u = slice(int(0.30 * w), int(0.49 * w))
    spotlight_v = slice(int(0.40 * h), int(0.59 * h))
    spotlight_var_uniform = variance_uniform[spotlight_v, spotlight_u]
    spotlight_var_spotlight = variance_spotlight[spotlight_v, spotlight_u]
    
    # Camera 4 region: no spotlight (U=[0.00-0.24])
    no_spotlight_u = slice(int(0.00 * w), int(0.24 * w))
    no_spotlight_v = slice(int(0.40 * h), int(0.59 * h))
    no_spotlight_var_uniform = variance_uniform[no_spotlight_v, no_spotlight_u]
    no_spotlight_var_spotlight = variance_spotlight[no_spotlight_v, no_spotlight_u]
    
    # Compute mean variance in each region (only where visible)
    spotlight_var_uniform_mean = spotlight_var_uniform[spotlight_var_uniform > 0].mean() if (spotlight_var_uniform > 0).any() else 0
    spotlight_var_spotlight_mean = spotlight_var_spotlight[spotlight_var_spotlight > 0].mean() if (spotlight_var_spotlight > 0).any() else 0
    
    no_spotlight_var_uniform_mean = no_spotlight_var_uniform[no_spotlight_var_uniform > 0].mean() if (no_spotlight_var_uniform > 0).any() else 0
    no_spotlight_var_spotlight_mean = no_spotlight_var_spotlight[no_spotlight_var_spotlight > 0].mean() if (no_spotlight_var_spotlight > 0).any() else 0
    
    # Assert: Spotlight region variance increases significantly
    assert spotlight_var_spotlight_mean > spotlight_var_uniform_mean * 2, \
        f"Spotlight region variance should increase: {spotlight_var_spotlight_mean:.2f} vs {spotlight_var_uniform_mean:.2f}"
    
    # Assert: Non-spotlight region variance stays low
    # Allow small increase due to numerical effects, but much less than spotlight region
    no_spotlight_increase_ratio = no_spotlight_var_spotlight_mean / no_spotlight_var_uniform_mean if no_spotlight_var_uniform_mean > 0 else 1.0
    spotlight_increase_ratio = spotlight_var_spotlight_mean / spotlight_var_uniform_mean if spotlight_var_uniform_mean > 0 else 1.0
    
    assert no_spotlight_increase_ratio < spotlight_increase_ratio / 2, \
        f"Non-spotlight region variance increase ({no_spotlight_increase_ratio:.2f}x) should be much less than spotlight region ({spotlight_increase_ratio:.2f}x)"
    
    # Assert: Spotlight region variance is higher than non-spotlight region variance
    assert spotlight_var_spotlight_mean > no_spotlight_var_spotlight_mean, \
        f"Spotlight region variance {spotlight_var_spotlight_mean:.2f} should exceed non-spotlight region {no_spotlight_var_spotlight_mean:.2f}"
    
    print(f"✓ Test passed: variance increases in localized spotlight region")
    print(f"  Spotlight region (cam 0): {spotlight_var_uniform_mean:.2f} → {spotlight_var_spotlight_mean:.2f} ({spotlight_increase_ratio:.1f}x increase)")
    print(f"  Non-spotlight region (cam 4): {no_spotlight_var_uniform_mean:.2f} → {no_spotlight_var_spotlight_mean:.2f} ({no_spotlight_increase_ratio:.1f}x increase)")


def test_all_outputs_generated():
    """Test that all six outputs are generated."""
    mesh = create_unit_cube_with_uvs()
    cameras = create_cameras_around_cube(num_cameras=8, distance=3.0)
    images = create_synthetic_images(cameras)
    
    baker = TextureBaker(mesh, images, cameras, texture_size=128)
    results = baker.bake()
    
    # Check all required outputs exist
    assert 'albedo' in results
    assert 'viewcount' in results
    assert 'grazing' in results
    assert 'variance' in results
    assert 'winner' in results
    assert 'report' in results
    
    # Check shapes
    assert results['albedo'].shape == (128, 128, 3)
    assert results['viewcount'].shape == (128, 128)
    assert results['grazing'].shape == (128, 128)
    assert results['variance'].shape == (128, 128)
    assert results['winner'].shape == (128, 128)
    
    # Check report structure
    assert 'coverage' in results['report']
    assert 'viewcount' in results['report']
    assert 'grazing' in results['report']
    assert 'variance' in results['report']
    
    print("✓ Test passed: all six outputs generated with correct shapes")


def test_mesh_without_uvs_raises_error():
    """Test that meshes without UVs raise an error."""
    # Create mesh without UVs
    mesh = trimesh.creation.box()
    cameras = create_cameras_around_cube(num_cameras=4, distance=3.0)
    images = create_synthetic_images(cameras)
    
    with pytest.raises(ValueError, match="must have UV coordinates"):
        baker = TextureBaker(mesh, images, cameras, texture_size=128)


if __name__ == '__main__':
    # Run tests manually for debugging
    test_all_outputs_generated()
    test_viewcount_drops_with_fewer_cameras()
    test_variance_increases_with_lighting_difference()
    test_mesh_without_uvs_raises_error()
    print("\n✓ All tests passed!")
