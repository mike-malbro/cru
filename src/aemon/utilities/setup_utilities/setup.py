import bpy
import math
from aemon.utilities.setup_utilities.camera_animation import add_camera_animation

def _resolve_render_engine(requested_engine):
    """Resolve render engine across Blender versions (EEVEE vs EEVEE Next)."""
    available = {
        item.identifier
        for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    }

    if requested_engine in available:
        return requested_engine

    aliases = {
        "BLENDER_EEVEE": "BLENDER_EEVEE_NEXT",
        "BLENDER_EEVEE_NEXT": "BLENDER_EEVEE",
    }
    alias = aliases.get(requested_engine)
    if alias and alias in available:
        print(f"⚠️ Render engine '{requested_engine}' not available. Using '{alias}'")
        return alias

    for fallback in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES", "BLENDER_WORKBENCH"):
        if fallback in available:
            print(f"⚠️ Render engine '{requested_engine}' not available. Using fallback '{fallback}'")
            return fallback

    # Last resort: use first available enum to avoid hard failure.
    if available:
        first = sorted(available)[0]
        print(f"⚠️ Render engine '{requested_engine}' not available. Using '{first}'")
        return first

    return requested_engine

def setup_scene(inputs):
    end_frame = int(inputs["end_frame"])
    camera_location = eval(inputs["camera_location"])
    camera_rotation = eval(inputs["camera_rotation"])
    render_engine = inputs["render_engine"]
    resolution_x = int(inputs["resolution_x"])
    resolution_y = int(inputs["resolution_y"])
    render_image_settings = inputs["render_image_settings"]
    render_image_settings_color_mode = inputs["render_image_settings_color_mode"]
    render_ffmpeg_format = inputs["render_ffmpeg_format"]
    render_film_transparent = inputs["render_film_transparent"] if isinstance(inputs["render_film_transparent"], bool) else inputs["render_film_transparent"].lower() == "true"
    scene_world_background = eval(inputs["scene_world_background"])
    end_render_buffer = int(inputs["end_render_buffer"])

    # Remove all objects and lighting in the scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # Add Camera
    bpy.ops.object.camera_add(location=camera_location, rotation=camera_rotation)
    camera = bpy.context.object

    # Add lighting to make objects visible
    # Add a sun light for general illumination
    bpy.ops.object.light_add(type='SUN', location=(10, 10, 10))
    sun_light = bpy.context.object
    sun_light.data.energy = 3.0
    sun_light.data.color = (1.0, 1.0, 1.0)
    
    # Add an area light for additional illumination
    bpy.ops.object.light_add(type='AREA', location=(-10, -10, 10))
    area_light = bpy.context.object
    area_light.data.energy = 5.0
    area_light.data.size = 10.0
    area_light.data.color = (1.0, 1.0, 1.0)

    # Set the render engine (with Blender version compatibility)
    bpy.context.scene.render.engine = _resolve_render_engine(render_engine)

    # Set the resolution
    bpy.context.scene.render.resolution_x = resolution_x
    bpy.context.scene.render.resolution_y = resolution_y

    # Set the output format and codec
    bpy.context.scene.render.image_settings.file_format = render_image_settings
    bpy.context.scene.render.ffmpeg.format = render_ffmpeg_format
    bpy.context.scene.render.image_settings.color_mode = render_image_settings_color_mode
    # bpy.context.scene.render.film_transparent = render_film_transparent

    # Set the world background color
    bpy.context.scene.world.use_nodes = True
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = scene_world_background

    # Set the frame range
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = end_frame + end_render_buffer

    # Apply the custom camera animation
    add_camera_animation(inputs)
