"""
Animation 6: Three Sentences Y-Axis Animation - CRU Account

Three sentences that load and appear sequentially with Y-axis movement animation.
Each sentence appears from below and moves up to visible position.

Supports two modes:
- "three_sentence": Original 3-sentence mode (animation_6_text_1, _2, _3)
- "three_tier": New 3-tiered mode for book series (animation_6_tier_1_text, _2, _3)

To use: Set animation_name to "6" in config/accounts/cru/model_inputs.json
"""

import bpy
import math
from typing import Dict, Any

from aemon.utilities.animation_utilities.text_systems.cru_three_tier_text import (
    create_three_tier_text_sequence,
)


def add_custom_animation(inputs: Dict[str, Any], folder_id) -> None:
    """
    Animation 6: Three Sentences Y-Axis Animation - CRU Account
    
    Creates 3 text objects that appear sequentially with Y-axis movement.
    Each sentence starts below camera view and animates up to visible position.
    
    Supports two modes:
    - "three_sentence": Uses animation_6_text_1, _2, _3 (original mode)
    - "three_tier": Uses animation_6_tier_1_text, _2, _3 (book series mode)
    
    Args:
        inputs: Configuration dictionary containing:
            - animation_6_text_mode: "three_sentence" or "three_tier" (default: "three_sentence")
            - For three_sentence mode:
              - animation_6_text_1: First sentence text
              - animation_6_text_2: Second sentence text
              - animation_6_text_3: Third sentence text
            - For three_tier mode:
              - animation_6_tier_1_text: Tier 1 text (main message)
              - animation_6_tier_2_text: Tier 2 text (follow-up 1)
              - animation_6_tier_3_text: Tier 3 text (follow-up 2)
            - end_frame: End frame for animation (default: 720)
            - animation_6_sentence_1_start_frame / animation_6_tier_1_start_frame: Frame when tier 1 starts (default: 60)
            - animation_6_sentence_1_visible_frame / animation_6_tier_1_visible_frame: Frame when tier 1 is visible (default: 180)
            - animation_6_sentence_2_start_frame / animation_6_tier_2_start_frame: Frame when tier 2 starts (default: 240)
            - animation_6_sentence_2_visible_frame / animation_6_tier_2_visible_frame: Frame when tier 2 is visible (default: 360)
            - animation_6_sentence_3_start_frame / animation_6_tier_3_start_frame: Frame when tier 3 starts (default: 420)
            - animation_6_sentence_3_visible_frame / animation_6_tier_3_visible_frame: Frame when tier 3 is visible (default: 540)
            - animation_6_y_start: Starting Y position (below view, default: -100)
            - animation_6_y_visible: Visible Y position (default: -50)
            - animation_6_y_spacing: Vertical spacing between sentences (default: 15)
        folder_id: Optional folder ID (not used)
    """
    # Determine which mode to use
    text_mode = inputs.get("animation_6_text_mode", "three_sentence")
    
    if text_mode == "three_tier":
        # Use new 3-tiered text system for book series
        print("🎬 ANIMATION 6: Three-Tiered Text Mode - CRU Account (Book Series)")
        
        tier_1_text = inputs.get("animation_6_tier_1_text", "Tier 1 text")
        tier_2_text = inputs.get("animation_6_tier_2_text", "Tier 2 text")
        tier_3_text = inputs.get("animation_6_tier_3_text", "Tier 3 text")
        
        # Map tier timing to the format expected by create_three_tier_text_sequence
        # Use tier-specific timing if available, otherwise fall back to sentence timing
        inputs["animation_6_tier_1_start_frame"] = inputs.get(
            "animation_6_tier_1_start_frame",
            inputs.get("animation_6_sentence_1_start_frame", 60)
        )
        inputs["animation_6_tier_1_visible_frame"] = inputs.get(
            "animation_6_tier_1_visible_frame",
            inputs.get("animation_6_sentence_1_visible_frame", 180)
        )
        inputs["animation_6_tier_2_start_frame"] = inputs.get(
            "animation_6_tier_2_start_frame",
            inputs.get("animation_6_sentence_2_start_frame", 240)
        )
        inputs["animation_6_tier_2_visible_frame"] = inputs.get(
            "animation_6_tier_2_visible_frame",
            inputs.get("animation_6_sentence_2_visible_frame", 360)
        )
        inputs["animation_6_tier_3_start_frame"] = inputs.get(
            "animation_6_tier_3_start_frame",
            inputs.get("animation_6_sentence_3_start_frame", 420)
        )
        inputs["animation_6_tier_3_visible_frame"] = inputs.get(
            "animation_6_tier_3_visible_frame",
            inputs.get("animation_6_sentence_3_visible_frame", 540)
        )
        inputs["animation_6_y_visible_base"] = inputs.get("animation_6_y_visible", -50)
        
        create_three_tier_text_sequence(inputs, tier_1_text, tier_2_text, tier_3_text)
        return
    
    # Original three_sentence mode
    print("🎬 ANIMATION 6: Three Sentences Y-Axis Animation - CRU Account")
    print("📝 Creating 3 sentences with sequential Y-axis movement")
    
    # Get configuration with defaults
    end_frame = inputs.get("end_frame", 720)
    
    # Get sentence texts
    sentence_1_text = inputs.get("animation_6_text_1", "The first sentence appears.")
    sentence_2_text = inputs.get("animation_6_text_2", "The second sentence follows.")
    sentence_3_text = inputs.get("animation_6_text_3", "The third sentence completes.")
    
    # Get timing configuration
    sentence_1_start = inputs.get("animation_6_sentence_1_start_frame", 60)
    sentence_1_visible = inputs.get("animation_6_sentence_1_visible_frame", 180)
    sentence_2_start = inputs.get("animation_6_sentence_2_start_frame", 240)
    sentence_2_visible = inputs.get("animation_6_sentence_2_visible_frame", 360)
    sentence_3_start = inputs.get("animation_6_sentence_3_start_frame", 420)
    sentence_3_visible = inputs.get("animation_6_sentence_3_visible_frame", 540)
    
    # Get Y-axis positions
    y_start = inputs.get("animation_6_y_start", -100)  # Below camera view
    y_visible_base = inputs.get("animation_6_y_visible", -50)  # Visible position
    y_spacing = inputs.get("animation_6_y_spacing", 15)  # Spacing between sentences
    
    # Calculate Y positions for each sentence (stacked vertically)
    # Camera is at Y=-60 looking down -Y axis, so all text needs Y > -60 (more positive)
    # All sentences should be in front of camera (Y > -60)
    y_1 = y_visible_base + (y_spacing * 2)  # Top sentence (highest Y, most in front)
    y_2 = y_visible_base + y_spacing  # Middle sentence
    y_3 = y_visible_base  # Bottom sentence (lowest Y, but still in front)
    
    # Common settings for all text objects
    location_x = 0  # Centered on X
    location_z = 0  # Centered on Z
    scale = (0.15, 0.15, 0.15)  # Scale for readability
    rotation = (1.5708, 0, 0)  # 90° rotation on X axis (matches camera)
    color = (1.0, 0.0, 0.0, 1.0)  # Red emission (CRU brand)
    emission_strength = 2.0  # Standard emission strength
    
    # Create sentence 1
    print(f"📝 Creating sentence 1: '{sentence_1_text}'")
    sentence_1 = _create_sentence_text(
        name="Animation6Sentence1",
        text=sentence_1_text,
        location=(location_x, y_start, location_z),
        scale=scale,
        rotation=rotation,
        color=color,
        emission_strength=emission_strength,
        start_frame=sentence_1_start,
        visible_frame=sentence_1_visible,
        end_frame=end_frame,
        target_y=y_1
    )
    
    # Create sentence 2
    print(f"📝 Creating sentence 2: '{sentence_2_text}'")
    sentence_2 = _create_sentence_text(
        name="Animation6Sentence2",
        text=sentence_2_text,
        location=(location_x, y_start, location_z),
        scale=scale,
        rotation=rotation,
        color=color,
        emission_strength=emission_strength,
        start_frame=sentence_2_start,
        visible_frame=sentence_2_visible,
        end_frame=end_frame,
        target_y=y_2
    )
    
    # Create sentence 3
    print(f"📝 Creating sentence 3: '{sentence_3_text}'")
    sentence_3 = _create_sentence_text(
        name="Animation6Sentence3",
        text=sentence_3_text,
        location=(location_x, y_start, location_z),
        scale=scale,
        rotation=rotation,
        color=color,
        emission_strength=emission_strength,
        start_frame=sentence_3_start,
        visible_frame=sentence_3_visible,
        end_frame=end_frame,
        target_y=y_3
    )
    
    print(f"✅ ANIMATION 6: Created 3 sentences with Y-axis animation")
    print(f"   Sentence 1: '{sentence_1_text}' - Y position: {y_1} (appears at frame {sentence_1_start}, visible at {sentence_1_visible})")
    print(f"   Sentence 2: '{sentence_2_text}' - Y position: {y_2} (appears at frame {sentence_2_start}, visible at {sentence_2_visible})")
    print(f"   Sentence 3: '{sentence_3_text}' - Y position: {y_3} (appears at frame {sentence_3_start}, visible at {sentence_3_visible})")
    print(f"   Camera at Y=-60, all sentences positioned at Y > -60 (in front of camera)")


def _create_sentence_text(
    name: str,
    text: str,
    location: tuple,
    scale: tuple,
    rotation: tuple,
    color: tuple,
    emission_strength: float,
    start_frame: int,
    visible_frame: int,
    end_frame: int,
    target_y: float
) -> bpy.types.Object:
    """
    Create a text object with Y-axis animation.
    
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
    
    # Set initial location (below camera view)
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


def _create_emission_material(name: str, color: tuple, emission_strength: float) -> bpy.types.Material:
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

