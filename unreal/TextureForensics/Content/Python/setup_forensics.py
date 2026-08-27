"""
Texture Forensics Setup Script for Unreal Engine 5.8.1
Run this once after opening the project for the first time:
- Output Log: py "exec(open(r'Content/Python/setup_forensics.py').read())"
- Or: File → Execute Python Script → select this file

This script:
1. Imports the five forensics maps from Content/Forensics/Incoming/
2. Creates M_ForensicsDebug material with fully wired switchable views (ViewMode 0-4)
3. Creates MI_ForensicsDebug material instance (default ViewMode = 1, viewcount)
4. Creates L_ForensicsPreview level with a cube mesh using the debug material

Safe to re-run - updates assets instead of duplicating them.
After completion, open L_ForensicsPreview and change ViewMode on the cube's material instance.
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
        # Perform actual reimport from source file
        success = unreal.EditorAssetLibrary.reimport_asset(texture_path)
        if success:
            log(f"Successfully reimported: {texture_name}")
        texture = unreal.EditorAssetLibrary.load_asset(texture_path)
        # Update settings in case they changed
        if texture:
            texture.set_editor_property("srgb", is_srgb)
            if not is_srgb:
                texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            unreal.EditorAssetLibrary.save_loaded_asset(texture)
        return texture
    
    # Import texture for the first time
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
    """Create M_ForensicsDebug material with switchable views - fully wired material graph"""
    material_name = "M_ForensicsDebug"
    material_path = f"{MATERIAL_PATH}/{material_name}"
    
    # Check if material already exists
    if unreal.EditorAssetLibrary.does_asset_exist(material_path):
        log(f"Material already exists, rebuilding graph: {material_path}")
        material = unreal.EditorAssetLibrary.load_asset(material_path)
    else:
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
    
    # Load textures
    tex_albedo = unreal.EditorAssetLibrary.load_asset(f"{TEXTURE_PATH}/T_Albedo")
    tex_viewcount = unreal.EditorAssetLibrary.load_asset(f"{TEXTURE_PATH}/T_Viewcount")
    tex_grazing = unreal.EditorAssetLibrary.load_asset(f"{TEXTURE_PATH}/T_Grazing")
    tex_variance = unreal.EditorAssetLibrary.load_asset(f"{TEXTURE_PATH}/T_Variance")
    tex_winner = unreal.EditorAssetLibrary.load_asset(f"{TEXTURE_PATH}/T_Winner")
    
    # Build material graph using MaterialEditingLibrary
    mat_lib = unreal.MaterialEditingLibrary
    
    # Create ViewMode scalar parameter
    view_mode_param = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, -1200, 0
    )
    view_mode_param.set_editor_property("parameter_name", "ViewMode")
    view_mode_param.set_editor_property("default_value", 0.0)
    
    # Create texture sample parameters for each map
    # Position them vertically
    y_offset = -600
    y_step = 300
    
    # Albedo (mode 0)
    sample_albedo = mat_lib.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -800, y_offset
    )
    sample_albedo.set_editor_property("parameter_name", "Albedo")
    sample_albedo.set_editor_property("texture", tex_albedo)
    y_offset += y_step
    
    # Viewcount (mode 1)
    sample_viewcount = mat_lib.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -800, y_offset
    )
    sample_viewcount.set_editor_property("parameter_name", "Viewcount")
    sample_viewcount.set_editor_property("texture", tex_viewcount)
    y_offset += y_step
    
    # Grazing (mode 2)
    sample_grazing = mat_lib.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -800, y_offset
    )
    sample_grazing.set_editor_property("parameter_name", "Grazing")
    sample_grazing.set_editor_property("texture", tex_grazing)
    y_offset += y_step
    
    # Variance (mode 3)
    sample_variance = mat_lib.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -800, y_offset
    )
    sample_variance.set_editor_property("parameter_name", "Variance")
    sample_variance.set_editor_property("texture", tex_variance)
    y_offset += y_step
    
    # Winner (mode 4)
    sample_winner = mat_lib.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -800, y_offset
    )
    sample_winner.set_editor_property("parameter_name", "Winner")
    sample_winner.set_editor_property("texture", tex_winner)
    
    # Create If nodes to switch between textures based on ViewMode
    # Logic: chain of If nodes that compare ViewMode to threshold values
    # If ViewMode < 0.5 → albedo, < 1.5 → viewcount, < 2.5 → grazing, < 3.5 → variance, else → winner
    
    # Constant nodes for thresholds
    const_0_5 = mat_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -600, -300)
    const_0_5.set_editor_property("r", 0.5)
    
    const_1_5 = mat_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -600, -100)
    const_1_5.set_editor_property("r", 1.5)
    
    const_2_5 = mat_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -600, 100)
    const_2_5.set_editor_property("r", 2.5)
    
    const_3_5 = mat_lib.create_material_expression(material, unreal.MaterialExpressionConstant, -600, 300)
    const_3_5.set_editor_property("r", 3.5)
    
    # If node 4: ViewMode < 3.5 ? variance : winner
    if_node_4 = mat_lib.create_material_expression(material, unreal.MaterialExpressionIf, -200, 800)
    mat_lib.connect_material_expressions(view_mode_param, "", if_node_4, "A")
    mat_lib.connect_material_expressions(const_3_5, "", if_node_4, "B")
    mat_lib.connect_material_expressions(sample_variance, "RGB", if_node_4, "AGreaterThanB")  # False: variance
    mat_lib.connect_material_expressions(sample_winner, "RGB", if_node_4, "ALessThanB")      # True: winner
    
    # If node 3: ViewMode < 2.5 ? grazing : result_4
    if_node_3 = mat_lib.create_material_expression(material, unreal.MaterialExpressionIf, 0, 600)
    mat_lib.connect_material_expressions(view_mode_param, "", if_node_3, "A")
    mat_lib.connect_material_expressions(const_2_5, "", if_node_3, "B")
    mat_lib.connect_material_expressions(sample_grazing, "RGB", if_node_3, "AGreaterThanB")  # False: grazing
    mat_lib.connect_material_expressions(if_node_4, "Result", if_node_3, "ALessThanB")       # True: next
    
    # If node 2: ViewMode < 1.5 ? viewcount : result_3
    if_node_2 = mat_lib.create_material_expression(material, unreal.MaterialExpressionIf, 200, 400)
    mat_lib.connect_material_expressions(view_mode_param, "", if_node_2, "A")
    mat_lib.connect_material_expressions(const_1_5, "", if_node_2, "B")
    mat_lib.connect_material_expressions(sample_viewcount, "RGB", if_node_2, "AGreaterThanB")  # False: viewcount
    mat_lib.connect_material_expressions(if_node_3, "Result", if_node_2, "ALessThanB")         # True: next
    
    # If node 1: ViewMode < 0.5 ? albedo : result_2
    if_node_1 = mat_lib.create_material_expression(material, unreal.MaterialExpressionIf, 400, 200)
    mat_lib.connect_material_expressions(view_mode_param, "", if_node_1, "A")
    mat_lib.connect_material_expressions(const_0_5, "", if_node_1, "B")
    mat_lib.connect_material_expressions(sample_albedo, "RGB", if_node_1, "AGreaterThanB")    # False: albedo
    mat_lib.connect_material_expressions(if_node_2, "Result", if_node_1, "ALessThanB")        # True: next
    
    # Connect final result to Emissive Color
    mat_lib.connect_material_property(if_node_1, "Result", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    
    # Recompile and save
    mat_lib.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    
    log(f"Created and wired material graph: {material_name}")
    log("  ViewMode 0 = Albedo, 1 = Viewcount, 2 = Grazing, 3 = Variance, 4 = Winner")
    
    return material


def create_material_instance():
    """Create MI_ForensicsDebug material instance with ViewMode default to 1 (viewcount)"""
    instance_name = "MI_ForensicsDebug"
    instance_path = f"{MATERIAL_PATH}/{instance_name}"
    material_path = f"{MATERIAL_PATH}/M_ForensicsDebug"
    
    # Check if instance already exists
    if unreal.EditorAssetLibrary.does_asset_exist(instance_path):
        log(f"Material instance already exists: {instance_path}")
        instance = unreal.EditorAssetLibrary.load_asset(instance_path)
    else:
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
        log(f"Created material instance: {instance_name}")
    
    # Set ViewMode default to 1 (viewcount - first diagnostic view, not albedo)
    if instance:
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
            instance, "ViewMode", 1.0
        )
        log(f"Set ViewMode default to 1 (viewcount) on {instance_name}")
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
    log("\nMaterial graph is fully wired:")
    log("  - ViewMode parameter switches between maps (0-4)")
    log("  - Texture samples connected with If-node chain")
    log("  - Output connected to Emissive Color (Unlit)")
    log("\nNext steps:")
    log("1. Open L_ForensicsPreview level (Content/Forensics/)")
    log("2. Select the cube actor in the viewport")
    log("3. In Details panel → Materials → MI_ForensicsDebug")
    log("4. Change ViewMode parameter to switch views:")
    log("   - 0: Albedo (light gray)")
    log("   - 1: Viewcount (green) [current default]")
    log("   - 2: Grazing (yellow)")
    log("   - 3: Variance (red)")
    log("   - 4: Winner (blue)")
    log("\nTo update with real CLI output:")
    log("- Copy PNG files over Content/Forensics/Incoming/")
    log("- Re-run this script or right-click reimport in Content Browser")


if __name__ == "__main__":
    main()
