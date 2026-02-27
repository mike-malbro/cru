"""
CRU Three-Tiered Text System

Modular system for creating 3-tiered text animations for CRU account.
All text starts at y = -100 and animates onto the frame sequentially.
"""

import bpy
from typing import Dict, Any, Tuple


def create_three_tier_text_sequence(
    inputs: Dict[str, Any],
    tier_1_text: str,
    tier_2_text: str,
    tier_3_text: str
) -> None:
    """
    Create a 3-tiered text sequence with Y-axis animation.
    
    All text starts at y = -100 and animates sequentially to visible positions.
    
    Args:
        inputs: Configuration dictionary containing:
            - end_frame: End frame for animation (default: 720)
            - animation_6_tier_1_start_frame: Frame when tier 1 starts (default: 60)
            - animation_6_tier_1_visible_frame: Frame when tier 1 is visible (default: 180)
            - animation_6_tier_2_start_frame: Frame when tier 2 starts (default: 240)
            - animation_6_tier_2_visible_frame: Frame when tier 2 is visible (default: 360)
            - animation_6_tier_3_start_frame: Frame when tier 3 starts (default: 420)
            - animation_6_tier_3_visible_frame: Frame when tier 3 is visible (default: 540)
            - animation_6_y_start: Starting Y position (default: -100)
            - animation_6_y_visible_base: Base visible Y position (default: -50)
            - animation_6_y_spacing: Vertical spacing between tiers (default: 15)
            - animation_6_text_scale: Text scale tuple (default: (0.15, 0.15, 0.15))
            - animation_6_text_color: RGBA color tuple (default: (1.0, 0.0, 0.0, 1.0))
            - animation_6_emission_strength: Emission strength (default: 2.0)
        tier_1_text: First tier text (main message)
        tier_2_text: Second tier text (follow-up 1)
        tier_3_text: Third tier text (follow-up 2)
    """
    print("🎬 CRU Three-Tiered Text System: Creating 3-tiered text sequence")
    
    # Get configuration with defaults
    end_frame = inputs.get("end_frame", 720)
    
    # Get timing configuration
    tier_1_start = inputs.get("animation_6_tier_1_start_frame", 60)
    tier_1_visible = inputs.get("animation_6_tier_1_visible_frame", 180)
    tier_2_start = inputs.get("animation_6_tier_2_start_frame", 240)
    tier_2_visible = inputs.get("animation_6_tier_2_visible_frame", 360)
    tier_3_start = inputs.get("animation_6_tier_3_start_frame", 420)
    tier_3_visible = inputs.get("animation_6_tier_3_visible_frame", 540)
    
    # Get Y-axis positions
    y_start = inputs.get("animation_6_y_start", -100)  # Below camera view
    y_visible_base = inputs.get("animation_6_y_visible_base", -50)  # Visible position
    y_spacing = inputs.get("animation_6_y_spacing", 15)  # Spacing between tiers
    
    # Calculate Y positions for each tier (stacked vertically)
    # Camera is at Y=-60 looking down -Y axis, so all text needs Y > -60 (more positive)
    y_1 = y_visible_base + (y_spacing * 2)  # Top tier (highest Y, most in front)
    y_2 = y_visible_base + y_spacing  # Middle tier
    y_3 = y_visible_base  # Bottom tier (lowest Y, but still in front)
    
    # Get common settings
    location_x = 0  # Centered on X
    location_z = 0  # Centered on Z
    scale = inputs.get("animation_6_text_scale", (0.15, 0.15, 0.15))
    rotation = (1.5708, 0, 0)  # 90° rotation on X axis (matches camera)
    color = inputs.get("animation_6_text_color", (1.0, 0.0, 0.0, 1.0))  # Red emission (CRU brand)
    emission_strength = inputs.get("animation_6_emission_strength", 2.0)
    
    # Create tier 1
    print(f"📝 Creating tier 1: '{tier_1_text}'")
    _create_tier_text_object(
        name="CRUTier1",
        text=tier_1_text,
        location=(location_x, y_start, location_z),
        scale=scale,
        rotation=rotation,
        color=color,
        emission_strength=emission_strength,
        start_frame=tier_1_start,
        visible_frame=tier_1_visible,
        end_frame=end_frame,
        target_y=y_1
    )
    
    # Create tier 2
    print(f"📝 Creating tier 2: '{tier_2_text}'")
    _create_tier_text_object(
        name="CRUTier2",
        text=tier_2_text,
        location=(location_x, y_start, location_z),
        scale=scale,
        rotation=rotation,
        color=color,
        emission_strength=emission_strength,
        start_frame=tier_2_start,
        visible_frame=tier_2_visible,
        end_frame=end_frame,
        target_y=y_2
    )
    
    # Create tier 3
    print(f"📝 Creating tier 3: '{tier_3_text}'")
    _create_tier_text_object(
        name="CRUTier3",
        text=tier_3_text,
        location=(location_x, y_start, location_z),
        scale=scale,
        rotation=rotation,
        color=color,
        emission_strength=emission_strength,
        start_frame=tier_3_start,
        visible_frame=tier_3_visible,
        end_frame=end_frame,
        target_y=y_3
    )
    
    print(f"✅ CRU Three-Tiered Text: Created 3 tiers with Y-axis animation")
    print(f"   Tier 1: '{tier_1_text}' - Y position: {y_1} (appears at frame {tier_1_start}, visible at {tier_1_visible})")
    print(f"   Tier 2: '{tier_2_text}' - Y position: {y_2} (appears at frame {tier_2_start}, visible at {tier_2_visible})")
    print(f"   Tier 3: '{tier_3_text}' - Y position: {y_3} (appears at frame {tier_3_start}, visible at {tier_3_visible})")
    print(f"   Camera at Y=-60, all tiers positioned at Y > -60 (in front of camera)")


def _create_tier_text_object(
    name: str,
    text: str,
    location: Tuple[float, float, float],
    scale: Tuple[float, float, float],
    rotation: Tuple[float, float, float],
    color: Tuple[float, float, float, float],
    emission_strength: float,
    start_frame: int,
    visible_frame: int,
    end_frame: int,
    target_y: float
) -> bpy.types.Object:
    """
    Create a tier text object with Y-axis animation.
    
    Args:
        name: Object name
        text: Text content
        location: Initial location (x, y, z)
        scale: Text scale (x, y, z)
        rotation: Text rotation (x, y, z)
        color: RGBA color tuple
        emission_strength: Emission strength
        start_frame: Frame when animation starts
        visible_frame: Frame when text reaches visible position
        end_frame: End frame for animation
        target_y: Target Y position (visible position)
        
    Returns:
        Created text object
    """
    # Create text object
    text_data = bpy.data.curves.new(type="FONT", name=name)
    text_object = bpy.data.objects.new(name, text_data)
    
    # Set text properties
    text_object.data.body = text
    text_object.data.align_x = 'CENTER'
    text_object.data.align_y = 'CENTER'
    
    # Set initial location (below camera view at y = -100)
    text_object.location = (location[0], location[1], location[2])
    text_object.scale = scale
    text_object.rotation_euler = rotation
    
    # Link to scene
    bpy.context.scene.collection.objects.link(text_object)
    
    # Create emission material
    material = _create_emission_material(name, color, emission_strength)
    text_object.active_material = material
    
    # Set initial position (hidden below camera view)
    text_object.location = (location[0], location[1], location[2])
    text_object.keyframe_insert(data_path="location", frame=start_frame)
    
    # Animate to visible position
    text_object.location = (location[0], target_y, location[2])
    text_object.keyframe_insert(data_path="location", frame=visible_frame)
    
    # Keep visible until end_frame
    text_object.location = (location[0], target_y, location[2])
    text_object.keyframe_insert(data_path="location", frame=end_frame)
    
    # Set smooth interpolation for Y-axis movement
    if text_object.animation_data and text_object.animation_data.action:
        for fcurve in text_object.animation_data.action.fcurves:
            if fcurve.data_path == "location" and fcurve.array_index == 1:  # Y-axis
                for keyframe in fcurve.keyframe_points:
                    keyframe.interpolation = 'BEZIER'
                    keyframe.handle_left_type = 'AUTO'
                    keyframe.handle_right_type = 'AUTO'
    
    return text_object


def _create_emission_material(name: str, color: Tuple[float, float, float, float], emission_strength: float) -> bpy.types.Material:
    """
    Create emission material for text.
    
    Args:
        name: Material name
        color: RGBA color tuple
        emission_strength: Emission strength
        
    Returns:
        Created material
    """
    material = bpy.data.materials.new(name=f"{name}_Material")
    material.use_nodes = True
    
    # Clear default nodes
    material.node_tree.nodes.clear()
    
    # Add emission node
    emission_node = material.node_tree.nodes.new(type='ShaderNodeEmission')
    emission_node.location = (0, 0)
    emission_node.inputs[0].default_value = color
    emission_node.inputs[1].default_value = emission_strength
    
    # Add output node
    output_node = material.node_tree.nodes.new(type='ShaderNodeOutputMaterial')
    output_node.location = (200, 0)
    
    # Connect nodes
    material.node_tree.links.new(emission_node.outputs[0], output_node.inputs[0])
    
    return material

