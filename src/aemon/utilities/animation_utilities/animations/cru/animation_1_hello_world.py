"""
Animation 1 Hello World: CRU Account

The simplest AEMON animation for CRU account - just displays "Hello World" text.
This is a CRU-specific implementation of the Hello World archetype.

To use: Set animation_name to "1_hello_world" in model_inputs.json (when using CRU account)
"""

import bpy
from aemon.utilities.animation_utilities.subanimations.text_hello_world import add_subanimation_text_hello_world


def add_custom_animation(inputs, folder_id):
    """
    Animation 1 Hello World: CRU Account
    
    The simplest AEMON animation for CRU account - just displays "Hello World" text.
    This is a CRU-specific implementation that uses the standard Hello World sub-animation.
    
    This animation demonstrates:
    - How to compose sub-animations for CRU account
    - Simple text creation and animation
    - Basic AEMON animation structure for account-specific implementations
    
    Args:
        inputs: Configuration dictionary
        folder_id: Optional folder ID (not used in simple animation)
    """
    print("🎬 ANIMATION: 1 Hello World - CRU Account")
    print("📝 This is the simplest AEMON animation for CRU account - Hello World!")
    
    # Add simple Hello World text sub-animation
    add_subanimation_text_hello_world(inputs)
    
    print("✅ ANIMATION: Hello World (CRU) completed")
    print("💡 TIP: This is the CRU account's Hello World animation!")
    print("💡 TIP: Add more sub-animations like add_subanimation_icosphere() or add_subanimation_logo()")

