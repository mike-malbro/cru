"""
CRU Content Archetype

Content generation archetype for the CRU account.
"""

from typing import Dict, Any
from .base_archetype import BaseContentArchetype


class CruContentArchetype(BaseContentArchetype):
    """
    CRU-specific content generation archetype.
    
    Generates content appropriate for the CRU brand and style.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize CRU content archetype."""
        super().__init__("cru", config)
        self.brand_line = "CRU - Creative Rendering Universe"
        self.base_keywords = "cru, 3d animation, blender, creative art, digital visualization"
    
    def generate_content(self) -> Dict[str, Any]:
        """
        Generate CRU-style content.
        
        Returns:
            Dictionary with generated content
        """
        animation_text = self.get_animation_text()
        
        title = animation_text if animation_text else f"CRU Animation {self.animation_name}"
        description = self.build_description(title, self.brand_line)
        keywords = self.build_keywords(self.base_keywords)
        
        return {
            'title': title,
            'description': description,
            'keywords': keywords,
            'message_to_the_world': animation_text
        }

