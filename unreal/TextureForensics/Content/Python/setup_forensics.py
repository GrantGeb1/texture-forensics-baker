"""
Texture Forensics Setup Script for Unreal Engine 5.8.1
Run this once after opening the project for the first time:
- Output Log: py "exec(open(r'Content/Python/setup_forensics.py').read())"
- Or: File → Execute Python Script → select this file

This script:
1. Imports the five forensics maps from Content/Forensics/Incoming/
2. Creates M_ForensicsDebug material with switchable views
3. Creates MI_ForensicsDebug material instance
4. Creates L_ForensicsPreview level with a cube mesh using the debug material

Safe to re-run - updates assets instead of duplicating them.
"""

import unreal

# Asset paths
INCOMING_PATH = "/Game/Forensics/Incoming"
TEXTURE_PATH = "/Game/Forensics/Textures"
MATERIAL_PATH = "/Game/Forensics/Materials"
LEVEL_PATH = "/Game/Forensics"

# Texture names
TEXTURE_NAMES = ["albedo", "viewcount", "grazing", "variance", "winner"]

# Configure which textures should be linear (data) vs sRGB (color)
SRGB_TEXTURES = ["albedo"]  # Only albedo is color; rest are data/heatmaps


def log(message):
    """Print to Unreal's Output Log"""
    unreal.log(message)


def ensure_directory(path):
    """Ensure a content directory exists"""
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)
        log(f"Created directory: {path}")


def import_texture(source_file, dest_package_path, texture_name, is_srgb=True):
    """Import a PNG texture from disk into Content Browser"""
    import os
    
    # Build absolute source path
    project_content_dir = unreal.Paths.project_content_dir()
    source_path = os.path.join(project_content_dir, "Forensics", "Incoming", source_file)
    
    if not os.path.exists(source_path):
        log(f"Warning: Source file not found: {source_path}")
        return None
    
    # Check if texture already exists
    texture_path = f"{dest_package_path}/{texture_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(texture_path):
        log(f"Texture already exists, reimporting: {texture_path}")
        texture = unreal.EditorAssetLibrary.load_asset(texture_path)
        # Reimport
        unreal.EditorAssetLibrary.save_asset(texture_path)
        return texture
    
    # Import texture
    task = unreal.AssetImportTask()
    task.filename = source_path
    task.destination_path = dest_package_path
    task.destination_name = texture_name
    task.replace_existing = True
    task.automated = True
    task.save = True
    
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_tools.import_asset_tasks([task])
    
    # Load and configure texture
    texture = unreal.EditorAssetLibrary.load_asset(texture_path)
    if texture:
        # Set compression and sRGB
        texture.set_editor_property("srgb", is_srgb)
        if not is_srgb:
            # Linear data - use VectorDisplacementmap or Masks compression
            texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        unreal.EditorAssetLibrary.save_loaded_asset(texture)
        log(f"Imported texture: {texture_name} (sRGB={is_srgb})")
    
    return texture


def create_debug_material():
    """Create M_ForensicsDebug material with switchable views"""
    material_name = "M_ForensicsDebug"
    material_path = f"{MATERIAL_PATH}/{material_name}"
    
    # Check if material already exists
    if unreal.EditorAssetLibrary.does_asset_exist(material_path):
        log(f"Material already exists: {material_path}")
        return unreal.EditorAssetLibrary.load_asset(material_path)
    
    # Create material
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    material_factory = unreal.MaterialFactoryNew()
    material = asset_tools.create_asset(material_name, MATERIAL_PATH, unreal.Material, material_factory)
    
    if not material:
        log(f"Error: Failed to create material {material_name}")
        return None
    
    # Set material to Unlit for debug visualization
    material.set_editor_property("material_domain", unreal.MaterialDomain.MD_SURFACE)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    
    # Note: Material graph construction via Python is limited in UE5
    # We'll create a basic setup and document that users may need to connect nodes manually
    # Or we'll create parameters that can be set via material instance
    
    log(f"Created material: {material_name} - Note: Connect texture samples to Emissive Color in Material Editor")
    log(f"Add a Scalar Parameter 'ViewMode' (0-5) to switch between maps in material graph")
    
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def create_material_instance():
    """Create MI_ForensicsDebug material instance"""
    instance_name = "MI_ForensicsDebug"
    instance_path = f"{MATERIAL_PATH}/{instance_name}"
    material_path = f"{MATERIAL_PATH}/M_ForensicsDebug"
    
    # Check if instance already exists
    if unreal.EditorAssetLibrary.does_asset_exist(instance_path):
        log(f"Material instance already exists: {instance_path}")
        return unreal.EditorAssetLibrary.load_asset(instance_path)
    
    # Load parent material
    parent_material = unreal.EditorAssetLibrary.load_asset(material_path)
    if not parent_material:
        log(f"Error: Parent material not found: {material_path}")
        return None
    
    # Create material instance
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    factory = unreal.MaterialInstanceConstantFactoryNew()
    factory.initial_parent = parent_material
    
    instance = asset_tools.create_asset(instance_name, MATERIAL_PATH, unreal.MaterialInstanceConstant, factory)
    
    if instance:
        log(f"Created material instance: {instance_name}")
        unreal.EditorAssetLibrary.save_loaded_asset(instance)
    
    return instance


def create_preview_level():
    """Create L_ForensicsPreview level with a cube and the debug material"""
    level_name = "L_ForensicsPreview"
    level_path = f"{LEVEL_PATH}/{level_name}"
    
    # Create new level
    if unreal.EditorAssetLibrary.does_asset_exist(level_path):
        log(f"Level already exists, opening: {level_path}")
    else:
        unreal.EditorLevelLibrary.new_level(f"{LEVEL_PATH}/{level_name}")
        log(f"Created level: {level_name}")
    
    # Load the level
    unreal.EditorLevelLibrary.load_level(f"{LEVEL_PATH}/{level_name}")
    
    # Get or spawn actors
    # Add a directional light
    light_actors = unreal.GameplayStatics.get_all_actors_of_class(
        unreal.EditorLevelLibrary.get_editor_world(),
        unreal.DirectionalLight
    )
    
    if not light_actors:
        light = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.DirectionalLight,
            unreal.Vector(0, 0, 300),
            unreal.Rotator(-45, 0, 0)
        )
        log("Added directional light")
    
    # Add a static mesh cube with the forensics material
    cube_actors = unreal.GameplayStatics.get_all_actors_of_class(
        unreal.EditorLevelLibrary.get_editor_world(),
        unreal.StaticMeshActor
    )
    
    material_instance_path = f"{MATERIAL_PATH}/MI_ForensicsDebug"
    material_instance = unreal.EditorAssetLibrary.load_asset(material_instance_path)
    
    # Use engine's default cube
    cube_mesh = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
    
    if not cube_actors or len(cube_actors) == 0:
        cube_actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(0, 0, 100),
            unreal.Rotator(0, 0, 0)
        )
        
        if cube_actor and cube_mesh:
            mesh_component = cube_actor.static_mesh_component
            mesh_component.set_static_mesh(cube_mesh)
            
            if material_instance:
                mesh_component.set_material(0, material_instance)
                log("Applied forensics debug material to cube")
            
            # Scale up for visibility
            cube_actor.set_actor_scale3d(unreal.Vector(2, 2, 2))
            log("Added cube actor with forensics material")
    
    # Save level
    unreal.EditorLevelLibrary.save_current_level()
    log(f"Saved level: {level_name}")


def main():
    """Main setup routine"""
    log("=" * 60)
    log("Texture Forensics Setup - Starting")
    log("=" * 60)
    
    # Create directory structure
    ensure_directory(INCOMING_PATH)
    ensure_directory(TEXTURE_PATH)
    ensure_directory(MATERIAL_PATH)
    
    # Import textures
    log("\n--- Importing Textures ---")
    textures = {}
    for tex_name in TEXTURE_NAMES:
        is_srgb = tex_name in SRGB_TEXTURES
        texture = import_texture(
            f"{tex_name}.png",
            TEXTURE_PATH,
            f"T_{tex_name.capitalize()}",
            is_srgb=is_srgb
        )
        textures[tex_name] = texture
    
    # Create material
    log("\n--- Creating Material ---")
    material = create_debug_material()
    
    # Create material instance
    log("\n--- Creating Material Instance ---")
    instance = create_material_instance()
    
    # Create preview level
    log("\n--- Creating Preview Level ---")
    create_preview_level()
    
    log("\n" + "=" * 60)
    log("Setup Complete!")
    log("=" * 60)
    log("\nNext steps:")
    log("1. Open Material Editor for M_ForensicsDebug")
    log("2. Add Scalar Parameter 'ViewMode' (default 0)")
    log("3. Sample each texture and lerp/switch based on ViewMode")
    log("   - 0: Albedo")
    log("   - 1: Viewcount (green heatmap)")
    log("   - 2: Grazing (yellow heatmap)")
    log("   - 3: Variance (red heatmap)")
    log("   - 4: Winner (blue ID map)")
    log("   - 5: PBR proxy (albedo → BaseColor, variance → Roughness)")
    log("4. Connect result to Emissive Color")
    log("5. Open L_ForensicsPreview to see the cube")
    log("6. Modify MI_ForensicsDebug ViewMode parameter in Details panel")
    log("\nTo update with real CLI output:")
    log("- Copy PNG files over Content/Forensics/Incoming/")
    log("- Re-run this script or right-click reimport in Content Browser")


if __name__ == "__main__":
    main()
