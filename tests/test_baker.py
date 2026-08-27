"""Tests for texture forensics baker."""

import numpy as np
import pytest
import trimesh

from texture_forensics import TextureBaker


def create_unit_cube_with_uvs():
    """Create a unit cube mesh with UV coordinates."""
    # Simple cube vertices
    vertices = np.array([
        [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],  # Front face
        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1],  # Back face
    ], dtype=np.float32)
    
    # Cube faces (12 triangles, 2 per face)
    faces = np.array([
        # Front (z=0)
        [0, 1, 2], [0, 2, 3],
        # Back (z=1)
        [5, 4, 7], [5, 7, 6],
        # Left (x=0)
        [4, 0, 3], [4, 3, 7],
        # Right (x=1)
        [1, 5, 6], [1, 6, 2],
        # Bottom (y=0)
        [4, 5, 1], [4, 1, 0],
        # Top (y=1)
        [3, 2, 6], [3, 6, 7],
    ], dtype=np.int32)
    
    # UV coordinates for each vertex (simple box unwrap)
    # Each face gets a section of the UV space
    uvs = np.array([
        # Front face
        [0.25, 0.33], [0.5, 0.33], [0.5, 0.66], [0.25, 0.66],
        # Back face
        [0.5, 0.33], [0.75, 0.33], [0.75, 0.66], [0.5, 0.66],
        # Left face
        [0.0, 0.33], [0.25, 0.33], [0.25, 0.66], [0.0, 0.66],
        # Right face
        [0.75, 0.33], [1.0, 0.33], [1.0, 0.66], [0.75, 0.66],
        # Bottom face
        [0.25, 0.0], [0.5, 0.0], [0.5, 0.33], [0.25, 0.33],
        # Top face
        [0.25, 0.66], [0.5, 0.66], [0.5, 1.0], [0.25, 1.0],
    ], dtype=np.float32)
    
    # Map UV indices to face indices (each face uses different UV coords)
    # We need to expand vertices for each face to have unique UVs
    vertices_expanded = []
    uvs_expanded = []
    faces_new = []
    
    for i, face in enumerate(faces):
        start_idx = len(vertices_expanded)
        for v_idx in face:
            vertices_expanded.append(vertices[v_idx])
            # Assign UVs based on face group
            face_group = i // 2
            local_v = i % 2 * 2 + (np.where(face == v_idx)[0][0] if v_idx in face else 0)
            
            # Simple UV assignment: map each face to part of texture
            if i < 2:  # Front
                uv = [[0.25, 0.33], [0.5, 0.33], [0.5, 0.66], [0.25, 0.66]]
            elif i < 4:  # Back
                uv = [[0.5, 0.33], [0.75, 0.33], [0.75, 0.66], [0.5, 0.66]]
            elif i < 6:  # Left
                uv = [[0.0, 0.33], [0.25, 0.33], [0.25, 0.66], [0.0, 0.66]]
            elif i < 8:  # Right
                uv = [[0.75, 0.33], [1.0, 0.33], [1.0, 0.66], [0.75, 0.66]]
            elif i < 10:  # Bottom
                uv = [[0.25, 0.0], [0.5, 0.0], [0.5, 0.33], [0.25, 0.33]]
            else:  # Top
                uv = [[0.25, 0.66], [0.5, 0.66], [0.5, 1.0], [0.25, 1.0]]
            
            if i % 2 == 0:  # First triangle
                uv_order = [0, 1, 2]
            else:  # Second triangle
                uv_order = [0, 2, 3]
            
            uv_idx = [0, 1, 2][np.where(face == v_idx)[0][0] if v_idx in face else 0]
            uvs_expanded.append(uv[uv_order[uv_idx]])
        
        faces_new.append([start_idx, start_idx + 1, start_idx + 2])
    
    vertices_expanded = np.array(vertices_expanded, dtype=np.float32)
    uvs_expanded = np.array(uvs_expanded, dtype=np.float32)
    faces_new = np.array(faces_new, dtype=np.int32)
    
    # Center the cube at origin
    vertices_expanded -= 0.5
    
    mesh = trimesh.Trimesh(vertices=vertices_expanded, faces=faces_new)
    mesh.visual = trimesh.visual.TextureVisuals(uv=uvs_expanded)
    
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
    """Test that viewcount decreases when cameras are removed."""
    # Create test data
    mesh = create_unit_cube_with_uvs()
    cameras_8 = create_cameras_around_cube(num_cameras=8, distance=3.0)
    cameras_4 = cameras_8[:4]  # Remove 4 cameras
    
    images_8 = create_synthetic_images(cameras_8)
    images_4 = create_synthetic_images(cameras_4)
    
    # Bake with 8 cameras
    baker_8 = TextureBaker(mesh, images_8, cameras_8, texture_size=128)
    results_8 = baker_8.bake()
    
    # Bake with 4 cameras
    baker_4 = TextureBaker(mesh, images_4, cameras_4, texture_size=128)
    results_4 = baker_4.bake()
    
    # Check that viewcount is lower with fewer cameras
    viewcount_8 = results_8['viewcount']
    viewcount_4 = results_4['viewcount']
    
    # Mean viewcount should be lower with fewer cameras
    mean_viewcount_8 = viewcount_8[viewcount_8 > 0].mean()
    mean_viewcount_4 = viewcount_4[viewcount_4 > 0].mean()
    
    assert mean_viewcount_4 < mean_viewcount_8, \
        f"Mean viewcount should decrease with fewer cameras: {mean_viewcount_4} >= {mean_viewcount_8}"
    
    # Total coverage might also decrease
    coverage_8 = results_8['report']['coverage']['covered_texels']
    coverage_4 = results_4['report']['coverage']['covered_texels']
    
    # With fewer cameras, some texels may not be visible
    assert coverage_4 <= coverage_8, \
        f"Coverage should not increase with fewer cameras: {coverage_4} > {coverage_8}"
    
    # Check report values
    assert results_8['report']['viewcount']['mean'] > results_4['report']['viewcount']['mean'], \
        "Report should show lower mean viewcount with fewer cameras"
    
    print(f"✓ Test passed: 8 cameras mean viewcount = {mean_viewcount_8:.2f}, "
          f"4 cameras mean viewcount = {mean_viewcount_4:.2f}")


def test_variance_increases_with_lighting_difference():
    """Test that variance increases when one camera has different lighting."""
    # Create test data
    mesh = create_unit_cube_with_uvs()
    cameras = create_cameras_around_cube(num_cameras=8, distance=3.0)
    
    # Create images: all uniform except one with bright spotlight
    base_color = (100, 100, 100)
    images_uniform = create_synthetic_images(cameras, base_color=base_color)
    images_with_spotlight = create_synthetic_images(cameras, base_color=base_color)
    
    # Make first camera much brighter (spotlight effect)
    images_with_spotlight[0] = np.full((512, 512, 3), (250, 250, 250), dtype=np.uint8)
    
    # Bake with uniform lighting
    baker_uniform = TextureBaker(mesh, images_uniform, cameras, texture_size=128)
    results_uniform = baker_uniform.bake()
    
    # Bake with spotlight
    baker_spotlight = TextureBaker(mesh, images_with_spotlight, cameras, texture_size=128)
    results_spotlight = baker_spotlight.bake()
    
    # Check that variance is higher with spotlight
    variance_uniform = results_uniform['variance']
    variance_spotlight = results_spotlight['variance']
    
    # Mean variance should be higher with lighting variation
    mean_variance_uniform = variance_uniform[variance_uniform > 0].mean() if variance_uniform.max() > 0 else 0
    mean_variance_spotlight = variance_spotlight[variance_spotlight > 0].mean() if variance_spotlight.max() > 0 else 0
    
    assert mean_variance_spotlight > mean_variance_uniform, \
        f"Mean variance should increase with lighting differences: {mean_variance_spotlight} <= {mean_variance_uniform}"
    
    # Max variance should be significantly higher
    max_variance_uniform = variance_uniform.max()
    max_variance_spotlight = variance_spotlight.max()
    
    assert max_variance_spotlight > max_variance_uniform, \
        f"Max variance should increase with lighting differences: {max_variance_spotlight} <= {max_variance_uniform}"
    
    # Check report values
    assert results_spotlight['report']['variance']['mean'] > results_uniform['report']['variance']['mean'], \
        "Report should show higher mean variance with lighting differences"
    
    print(f"✓ Test passed: uniform lighting mean variance = {mean_variance_uniform:.2f}, "
          f"spotlight lighting mean variance = {mean_variance_spotlight:.2f}")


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
