"""
Base Content Archetype

Base class for all content generation archetypes.
Provides common functionality for account-specific and animation-specific archetypes.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseContentArchetype(ABC):
    """
    Base class for content generation archetypes.
    
    All content archetypes should inherit from this class and implement
    the generate_content method.
    """
    
    def __init__(self, account_id: str, config: Dict[str, Any]):
        """
        Initialize the content archetype.
        
        Args:
            account_id: Account identifier (e.g., "aemon", "cru", "win", "autismo")
            config: Configuration dictionary
        """
        self.account_id = account_id
        self.config = config
        self.animation_name = config.get('animation_name', '')
        self.message_to_the_world = config.get('message_to_the_world', '')
    
    @abstractmethod
    def generate_content(self) -> Dict[str, Any]:
        """
        Generate content for the animation.
        
        Returns:
            Dictionary with generated content:
            - title: Video title
            - description: Video description
            - keywords: Video keywords/tags
            - message_to_the_world: Main message
        """
        pass
    
    def get_animation_text(self) -> str:
        """
        Get the animation text from config.
        
        Checks multiple possible keys:
        - animation_{animation_name}_text
        - message_to_the_world
        - animation_text
        
        Returns:
            Animation text or empty string
        """
        # Try animation-specific text first
        animation_text_key = f"animation_{self.animation_name}_text"
        text = self.config.get(animation_text_key, '')
        
        if text:
            return text
        
        # Fall back to message_to_the_world
        if self.message_to_the_world:
            return self.message_to_the_world
        
        # Fall back to generic animation_text
        return self.config.get('animation_text', '')
    
    def build_description(self, title: str, brand_line: str = "") -> str:
        """
        Build a description from title and brand line.
        
        Args:
            title: Video title
            brand_line: Brand-specific line to append
            
        Returns:
            Formatted description
        """
        if brand_line:
            return f"{title}\n\n{brand_line}"
        return title
    
    def build_keywords(self, base_keywords: str, animation_specific: str = "") -> str:
        """
        Build keywords string from base and animation-specific keywords.
        
        Args:
            base_keywords: Base keywords for the account
            animation_specific: Animation-specific keywords
            
        Returns:
            Combined keywords string
        """
        if animation_specific:
            return f"{base_keywords}, {animation_specific}"
        return base_keywords

