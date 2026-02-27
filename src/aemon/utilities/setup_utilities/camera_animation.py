#camera_animation.py

import bpy
import importlib.util
import os

# Function to import the camera animation script dynamically
def import_camera_script(camera_script_name, animations_directory):
    # Construct the file path for the camera script
    script_path = os.path.join(animations_directory, f"{camera_script_name}.py")
    spec = importlib.util.spec_from_file_location(f"{camera_script_name}", script_path)
    script_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script_module)
    return script_module

# Function to import and apply the camera animation
def add_camera_animation(inputs):
    # Extract the camera animation name from inputs, defaulting to "camera_1"
    camera_name = inputs.get('camera_name', '1')
    camera_script_name = f"camera_{camera_name}"  # 'camera_1', 'camera_2', etc.
    
    print(f"🎥 MODULAR CAMERA SYSTEM:")
    print(f"   📋 Camera name from inputs: {camera_name}")
    print(f"   📁 Loading camera script: {camera_script_name}")

    # Get the directory of the current script
    script_directory = os.path.dirname(os.path.realpath(__file__))

    # Define the path to the camera_animations directory
    animations_directory = os.path.join(script_directory, "camera_animations")

    # Import the camera script using the new function
    camera_script = import_camera_script(camera_script_name, animations_directory)

    camera_script.add_camera_animation(inputs)
    print(f"✅ Camera animation {camera_script_name} applied successfully")
