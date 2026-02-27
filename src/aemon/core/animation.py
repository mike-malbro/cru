"""
Animation management for AEMON.
"""

import os
import bpy
from typing import Dict, Any, Optional

from ..utils.logging import setup_logger


class AnimationManager:
    """
    Manages 3D animation creation and setup in Blender.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the Animation Manager.
        
        Args:
            config: Configuration dictionary
        """
        self.logger = setup_logger(__name__)
        self.config = config
    
    def setup(self, input_data: Dict[str, Any], content: Dict[str, Any]) -> Dict[str, Any]:
        """
        Setup animation based on input data and generated content.
        
        Args:
            input_data: Input data from Google Sheets
            content: Generated content (title, description, etc.)
            
        Returns:
            Animation configuration data
        """
        try:
            self.logger.info("🎨 Setting up 3D animation scene")
            print(f"🔍 DEBUG: AnimationManager received input_data keys: {list(input_data.keys())}")
            print(f"🔍 DEBUG: animation_name in input_data: {input_data.get('animation_name', 'NOT FOUND')}")
            
            # Setup Blender scene
            self._setup_scene(input_data)
            
            # Add custom animation
            animation_data = self._add_animation(input_data)
            
            # Update with content
            animation_data.update(content)
            
            self.logger.info("✅ Animation setup completed")
            return animation_data
            
        except Exception as e:
            self.logger.error(f"Failed to setup animation: {e}", exc_info=True)
            raise
    
    def _setup_scene(self, input_data: Dict[str, Any]) -> None:
        """Setup the Blender scene with basic configuration."""
        try:
            # Import setup utilities
            from ..utilities.setup_utilities.setup import setup_scene
            setup_scene(input_data)
            
            self.logger.info("✅ Scene setup completed")
            
        except Exception as e:
            self.logger.error(f"Failed to setup scene: {e}", exc_info=True)
            raise
    
    def _add_animation(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add custom animation to the scene."""
        try:
            # Debug logging for account_id propagation
            account_id = input_data.get("account_id")
            print(f"🔍 DEBUG: AnimationManager._add_animation - account_id: '{account_id}'")
            print(f"🔍 DEBUG: AnimationManager._add_animation - input_data keys: {list(input_data.keys())}")
            
            # Import animation utilities (original behavior)
            from ..utilities.animation_utilities.animation import add_custom_animation
            add_custom_animation(input_data, None)  # folder_id not needed for now
            
            self.logger.info("✅ Animation added to scene")
            
            # Count actual objects created in the scene
            all_objects = [obj.name for obj in bpy.data.objects]
            print(f"🔍 DEBUG: All objects in scene: {all_objects}")
            
            actual_objects = len([obj for obj in bpy.data.objects if not obj.name.startswith(('Camera', 'Light', 'Cube', 'Plane'))])
            print(f"🔍 DEBUG: Actual objects in scene after animation: {actual_objects}")
            
            # Show which objects are being counted
            counted_objects = [obj.name for obj in bpy.data.objects if not obj.name.startswith(('Camera', 'Light', 'Cube', 'Plane'))]
            print(f"🔍 DEBUG: Objects being counted: {counted_objects}")
            
            return {
                "animation_name": input_data.get("animation_name", "1"),
                "end_frame": input_data.get("end_frame", 240),
                "num_objects": actual_objects  # Use actual count instead of input data
            }
            
        except Exception as e:
            self.logger.error(f"Failed to add animation: {e}", exc_info=True)
            raise
