"""Core texture baking with forensic diagnostics."""

import json
import numpy as np
import cv2
import trimesh


class TextureBaker:
    """Multi-view texture baker with forensic diagnostic outputs."""
    
    def __init__(self, mesh, images, cameras, texture_size=512):
        """
        Initialize baker.
        
        Args:
            mesh: trimesh.Trimesh object with UV coordinates
            images: List of numpy arrays (H, W, 3) in RGB format
            cameras: List of camera dicts with 'K' (intrinsics), 'R' (rotation), 't' (translation)
            texture_size: Output texture resolution (width and height)
        """
        self.mesh = mesh
        self.images = images
        self.cameras = cameras
        self.texture_size = texture_size
        
        if not hasattr(mesh.visual, 'uv') or mesh.visual.uv is None:
            raise ValueError("Mesh must have UV coordinates")
        
        self.uvs = mesh.visual.uv
        
    def bake(self):
        """
        Bake textures with forensic diagnostics.
        
        Returns:
            dict with keys:
                - albedo: (H, W, 3) RGB texture
                - viewcount: (H, W) number of views per texel
                - grazing: (H, W) worst grazing angle per texel
                - variance: (H, W) color variance across views
                - winner: (H, W) index of winning camera per texel
                - report: dict with statistics
        """
        h, w = self.texture_size, self.texture_size
        
        # Initialize output buffers
        albedo_sum = np.zeros((h, w, 3), dtype=np.float64)
        albedo_count = np.zeros((h, w), dtype=np.float64)
        viewcount = np.zeros((h, w), dtype=np.int32)
        grazing_worst = np.zeros((h, w), dtype=np.float32)
        color_samples = [[] for _ in range(h * w)]
        winner_map = np.full((h, w), -1, dtype=np.int32)
        winner_weights = np.zeros((h, w), dtype=np.float32)
        
        # Get face normals
        face_normals = self.mesh.face_normals
        
        # Process each face
        for face_idx, face in enumerate(self.mesh.faces):
            # Get 3D vertices and UVs for this face
            verts_3d = self.mesh.vertices[face]
            uvs_face = self.uvs[face]
            normal = face_normals[face_idx]
            
            # Rasterize this face in UV space
            self._rasterize_face(
                verts_3d, uvs_face, normal, face_idx,
                albedo_sum, albedo_count, viewcount, grazing_worst,
                color_samples, winner_map, winner_weights, h, w
            )
        
        # Finalize outputs
        mask = albedo_count > 0
        albedo = np.zeros((h, w, 3), dtype=np.uint8)
        albedo[mask] = np.clip(albedo_sum[mask] / albedo_count[mask, None], 0, 255).astype(np.uint8)
        
        # Compute variance from collected color samples
        variance = np.zeros((h, w), dtype=np.float32)
        for i in range(h):
            for j in range(w):
                idx = i * w + j
                if len(color_samples[idx]) > 1:
                    samples = np.array(color_samples[idx])
                    variance[i, j] = np.mean(np.var(samples, axis=0))
        
        # Normalize grazing angle to [0, 1] range (0 = good, 1 = grazing)
        grazing = grazing_worst / (np.pi / 2)  # 90 degrees = worst
        
        # Generate report
        report = self._generate_report(viewcount, grazing, variance, mask)
        
        return {
            'albedo': albedo,
            'viewcount': viewcount,
            'grazing': grazing,
            'variance': variance,
            'winner': winner_map,
            'report': report,
        }
    
    def _rasterize_face(self, verts_3d, uvs_face, normal, face_idx,
                       albedo_sum, albedo_count, viewcount, grazing_worst,
                       color_samples, winner_map, winner_weights, h, w):
        """Rasterize a single face into texture space."""
        # Convert UV coordinates to pixel coordinates
        uv_pixels = uvs_face * np.array([w - 1, h - 1])
        
        # Get bounding box in texture space
        uv_min = np.floor(uv_pixels.min(axis=0)).astype(int)
        uv_max = np.ceil(uv_pixels.max(axis=0)).astype(int)
        uv_min = np.clip(uv_min, 0, [w - 1, h - 1])
        uv_max = np.clip(uv_max, 0, [w - 1, h - 1])
        
        # Check each pixel in bounding box
        for v in range(uv_min[1], uv_max[1] + 1):
            for u in range(uv_min[0], uv_max[0] + 1):
                pixel = np.array([u, v])
                
                # Compute barycentric coordinates
                bary = self._barycentric(pixel, uv_pixels)
                
                # Check if pixel is inside triangle
                if np.all(bary >= -1e-6) and np.all(bary <= 1.0 + 1e-6):
                    # Interpolate 3D position
                    pos_3d = np.sum(verts_3d * bary[:, None], axis=0)
                    
                    # Sample from each camera
                    for cam_idx, (image, camera) in enumerate(zip(self.images, self.cameras)):
                        color, weight, grazing_angle = self._sample_camera(
                            pos_3d, normal, image, camera
                        )
                        
                        if color is not None:
                            # Update buffers
                            albedo_sum[v, u] += color * weight
                            albedo_count[v, u] += weight
                            viewcount[v, u] += 1
                            grazing_worst[v, u] = max(grazing_worst[v, u], grazing_angle)
                            
                            # Store color sample for variance computation
                            idx = v * w + u
                            color_samples[idx].append(color)
                            
                            # Track winner (camera with highest weight)
                            if weight > winner_weights[v, u]:
                                winner_weights[v, u] = weight
                                winner_map[v, u] = cam_idx
    
    def _barycentric(self, point, triangle):
        """Compute barycentric coordinates of point in triangle."""
        v0 = triangle[1] - triangle[0]
        v1 = triangle[2] - triangle[0]
        v2 = point - triangle[0]
        
        d00 = np.dot(v0, v0)
        d01 = np.dot(v0, v1)
        d11 = np.dot(v1, v1)
        d20 = np.dot(v2, v0)
        d21 = np.dot(v2, v1)
        
        denom = d00 * d11 - d01 * d01
        if abs(denom) < 1e-10:
            return np.array([-1, -1, -1])
        
        v = (d11 * d20 - d01 * d21) / denom
        w = (d00 * d21 - d01 * d20) / denom
        u = 1.0 - v - w
        
        return np.array([u, v, w])
    
    def _sample_camera(self, pos_3d, normal, image, camera):
        """
        Sample color from a camera view.
        
        Returns:
            (color, weight, grazing_angle) or (None, 0, 0) if not visible
        """
        K = camera['K']
        R = camera['R']
        t = camera['t']
        
        # Transform to camera space
        pos_cam = R @ pos_3d + t
        
        # Check if behind camera
        if pos_cam[2] <= 0:
            return None, 0, 0
        
        # Project to image
        pos_img_h = K @ pos_cam
        pos_img = pos_img_h[:2] / pos_img_h[2]
        
        # Check if inside image bounds
        h, w = image.shape[:2]
        if pos_img[0] < 0 or pos_img[0] >= w or pos_img[1] < 0 or pos_img[1] >= h:
            return None, 0, 0
        
        # Compute view direction in world space
        view_dir_cam = -pos_cam / np.linalg.norm(pos_cam)
        view_dir_world = R.T @ view_dir_cam
        
        # Compute grazing angle (angle between normal and view direction)
        cos_angle = np.dot(normal, view_dir_world)
        
        # Backface culling
        if cos_angle <= 0:
            return None, 0, 0
        
        grazing_angle = np.arccos(np.clip(cos_angle, -1, 1))
        
        # Sample color with bilinear interpolation
        x, y = pos_img
        color = self._bilinear_sample(image, x, y)
        
        # Weight by cosine (less weight for grazing angles)
        weight = cos_angle
        
        return color, weight, grazing_angle
    
    def _bilinear_sample(self, image, x, y):
        """Bilinear interpolation for image sampling."""
        h, w = image.shape[:2]
        
        x0 = int(np.floor(x))
        x1 = min(x0 + 1, w - 1)
        y0 = int(np.floor(y))
        y1 = min(y0 + 1, h - 1)
        
        x0 = max(x0, 0)
        y0 = max(y0, 0)
        
        wa = (x1 - x) * (y1 - y)
        wb = (x - x0) * (y1 - y)
        wc = (x1 - x) * (y - y0)
        wd = (x - x0) * (y - y0)
        
        color = (wa * image[y0, x0] +
                wb * image[y0, x1] +
                wc * image[y1, x0] +
                wd * image[y1, x1])
        
        return color
    
    def _generate_report(self, viewcount, grazing, variance, mask):
        """Generate diagnostic statistics report."""
        valid_viewcount = viewcount[mask]
        valid_grazing = grazing[mask]
        valid_variance = variance[mask]
        
        report = {
            'texture_size': self.texture_size,
            'num_cameras': len(self.cameras),
            'coverage': {
                'total_texels': int(np.prod(viewcount.shape)),
                'covered_texels': int(np.sum(mask)),
                'coverage_ratio': float(np.sum(mask) / np.prod(viewcount.shape)),
            },
            'viewcount': {
                'min': int(valid_viewcount.min()) if len(valid_viewcount) > 0 else 0,
                'max': int(valid_viewcount.max()) if len(valid_viewcount) > 0 else 0,
                'mean': float(valid_viewcount.mean()) if len(valid_viewcount) > 0 else 0,
                'median': float(np.median(valid_viewcount)) if len(valid_viewcount) > 0 else 0,
            },
            'grazing': {
                'max_angle_deg': float(valid_grazing.max() * 90) if len(valid_grazing) > 0 else 0,
                'mean_angle_deg': float(valid_grazing.mean() * 90) if len(valid_grazing) > 0 else 0,
            },
            'variance': {
                'max': float(valid_variance.max()) if len(valid_variance) > 0 else 0,
                'mean': float(valid_variance.mean()) if len(valid_variance) > 0 else 0,
            },
        }
        
        return report
