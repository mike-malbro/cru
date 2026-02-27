#!/usr/bin/env python3
"""
Archetype Content Functions - Per-Animation Content Generation System

This module provides a registry system for archetype-specific content generation functions.
Each animation archetype (identified by animation_name) can have its own content generation
strategy (template-based, GPT-based, hybrid, etc.).

Supports account-specific content generation for all 4 accounts:
- aemon (main/primary)
- cru
- win
- autismo
"""

from typing import Dict, Any, Optional, Callable


# Registry mapping animation_name to content generation functions
ARCHETYPE_CONTENT_FUNCTIONS: Dict[str, Callable] = {}


def register_archetype_content(animation_name: str, content_func: Callable) -> None:
    """
    Register a content generation function for a specific animation archetype.
    
    Args:
        animation_name: Animation identifier (e.g., "1", "6", "10")
        content_func: Function that takes (config, account_id) and returns Dict[str, Any] with content
    """
    ARCHETYPE_CONTENT_FUNCTIONS[str(animation_name)] = content_func
    print(f"📝 Registered content function for animation: {animation_name}")


def get_archetype_content_function(animation_name: str) -> Optional[Callable]:
    """
    Get the content generation function for a specific animation archetype.
    
    Args:
        animation_name: Animation identifier
        
    Returns:
        Content generation function or None if not registered
    """
    return ARCHETYPE_CONTENT_FUNCTIONS.get(str(animation_name))


def aemon_content_function(config: Dict[str, Any], account_id: Optional[str] = None) -> Dict[str, Any]:
    """
    AEMON-specific content generation function.
    
    Generates content appropriate for the AEMON account brand and style.
    
    Args:
        config: Configuration dictionary containing animation_name, message_to_the_world, etc.
        account_id: Account identifier (should be "aemon")
        
    Returns:
        Dictionary with generated content (title, description, keywords, message_to_the_world)
    """
    animation_name = config.get('animation_name', '')
    message_to_the_world = config.get('message_to_the_world', config.get('animation_text', ''))
    
    # Use animation text if available, otherwise use message_to_the_world
    if not message_to_the_world:
        animation_text_key = f"animation_{animation_name}_text"
        message_to_the_world = config.get(animation_text_key, '')
    
    # Generate AEMON-style content
    title = message_to_the_world if message_to_the_world else f"AEMON Animation {animation_name}"
    description = f"{message_to_the_world}\n\nAEMON - Advanced Engine for Mathematical Object Networks"
    keywords = "aemon, 3d animation, blender, mathematical visualization, abstract art"
    
    return {
        'title': title,
        'description': description,
        'keywords': keywords,
        'message_to_the_world': message_to_the_world
    }


def cru_content_function(config: Dict[str, Any], account_id: Optional[str] = None) -> Dict[str, Any]:
    """
    CRU-specific content generation function.
    
    Generates content appropriate for the CRU account brand and style.
    
    Args:
        config: Configuration dictionary containing animation_name, message_to_the_world, etc.
        account_id: Account identifier (should be "cru")
        
    Returns:
        Dictionary with generated content (title, description, keywords, message_to_the_world)
    """
    animation_name = config.get('animation_name', '')
    message_to_the_world = config.get('message_to_the_world', config.get('animation_text', ''))
    
    # Use animation text if available, otherwise use message_to_the_world
    if not message_to_the_world:
        animation_text_key = f"animation_{animation_name}_text"
        message_to_the_world = config.get(animation_text_key, '')
    
    # Generate CRU-style content
    title = message_to_the_world if message_to_the_world else f"CRU Animation {animation_name}"
    description = f"{message_to_the_world}\n\nCRU - Creative Rendering Universe"
    keywords = "cru, 3d animation, blender, creative art, digital visualization"
    
    return {
        'title': title,
        'description': description,
        'keywords': keywords,
        'message_to_the_world': message_to_the_world
    }


def win_content_function(config: Dict[str, Any], account_id: Optional[str] = None) -> Dict[str, Any]:
    """
    WIN-specific content generation function.
    
    Generates content appropriate for the WIN account brand and style.
    
    Args:
        config: Configuration dictionary containing animation_name, message_to_the_world, etc.
        account_id: Account identifier (should be "win")
        
    Returns:
        Dictionary with generated content (title, description, keywords, message_to_the_world)
    """
    animation_name = config.get('animation_name', '')
    message_to_the_world = config.get('message_to_the_world', config.get('animation_text', ''))
    
    # Use animation text if available, otherwise use message_to_the_world
    if not message_to_the_world:
        animation_text_key = f"animation_{animation_name}_text"
        message_to_the_world = config.get(animation_text_key, '')
    
    # Generate WIN-style content
    title = message_to_the_world if message_to_the_world else f"$WIN Animation {animation_name}"
    description = f"{message_to_the_world}\n\n$WIN - Where Innovation Never Ends"
    keywords = "win, 3d animation, blender, innovation, digital art"
    
    return {
        'title': title,
        'description': description,
        'keywords': keywords,
        'message_to_the_world': message_to_the_world
    }


def autismo_content_function(config: Dict[str, Any], account_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Autismo-specific content generation function.
    
    Generates content appropriate for the Autismo account brand and style.
    
    Args:
        config: Configuration dictionary containing animation_name, message_to_the_world, etc.
        account_id: Account identifier (should be "autismo")
        
    Returns:
        Dictionary with generated content (title, description, keywords, message_to_the_world)
    """
    animation_name = config.get('animation_name', '')
    message_to_the_world = config.get('message_to_the_world', config.get('animation_text', ''))
    
    # Use animation text if available, otherwise use message_to_the_world
    if not message_to_the_world:
        animation_text_key = f"animation_{animation_name}_text"
        message_to_the_world = config.get(animation_text_key, '')
    
    # Generate Autismo-style content
    title = message_to_the_world if message_to_the_world else f"Autismo Animation {animation_name}"
    description = f"{message_to_the_world}\n\nAutismo - Authentic Artistic Expression"
    keywords = "autismo, 3d animation, blender, authentic art, creative expression"
    
    return {
        'title': title,
        'description': description,
        'keywords': keywords,
        'message_to_the_world': message_to_the_world
    }


def apply_archetype_content(config: Dict[str, Any], account_id: Optional[str] = None) -> bool:
    """
    Apply archetype-specific content generation to a configuration.
    
    Only applies if content is not already set, allowing manual override.
    Supports account-specific content generation for all 4 accounts.
    
    Args:
        config: Configuration dictionary that will be updated with generated content
        account_id: Optional account identifier (e.g., "aemon", "cru", "win", "autismo")
        
    Returns:
        True if content was applied, False otherwise
    """
    animation_name = config.get('animation_name')
    
    if not animation_name:
        return False
    
    # Check if content is already set (allow manual override)
    existing_title = config.get('title', '').strip()
    existing_description = config.get('description', '').strip()
    
    if existing_title and existing_description:
        print(f"ℹ️ Content already specified (title: {existing_title[:50]}...), skipping archetype content")
        return False
    
    # Check for account-specific content function FIRST (overrides any existing content)
    if account_id == "aemon":
        print(f"📝 Using AEMON content function for animation {animation_name}")
        content = aemon_content_function(config, account_id)
        
        if content:
            config.update(content)
            print(f"✅ AEMON content applied: {content.get('title', '')[:50]}...")
            return True
    
    elif account_id == "cru":
        print(f"📝 Using CRU content function for animation {animation_name}")
        content = cru_content_function(config, account_id)
        
        if content:
            config.update(content)
            print(f"✅ CRU content applied: {content.get('title', '')[:50]}...")
            return True
    
    elif account_id == "win":
        print(f"📝 Using WIN content function for animation {animation_name}")
        content = win_content_function(config, account_id)
        
        if content:
            config.update(content)
            print(f"✅ WIN content applied: {content.get('title', '')[:50]}...")
            return True
    
    elif account_id == "autismo":
        print(f"📝 Using Autismo content function for animation {animation_name}")
        content = autismo_content_function(config, account_id)
        
        if content:
            config.update(content)
            print(f"✅ Autismo content applied: {content.get('title', '')[:50]}...")
            return True
    
    # Check for archetype-specific function (per-animation registration)
    content_func = get_archetype_content_function(animation_name)
    
    if content_func:
        print(f"📝 Using archetype content function for animation {animation_name}")
        content = content_func(config, account_id)
        
        if content:
            config.update(content)
            print(f"✅ Archetype content applied: {content.get('title', '')[:50]}...")
            return True
    
    # No archetype-specific function found
    return False


def _initialize_default_registrations():
    """Initialize default content function registrations"""
    # Account-specific functions are handled by apply_archetype_content with account_id check
    # Per-animation registrations can be added here if needed
    pass


# Initialize on import
_initialize_default_registrations()

