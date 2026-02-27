# animation.py - CRU account: route to animations/cru/
import importlib.util
import os


def import_animation_script(animation_name, animations_dir):
    """
    Import animation script. For CRU, search animations/cru/ first, then root.
    """
    script_filename = f"animation_{animation_name}.py"

    search_paths = [
        os.path.join(animations_dir, "cru", script_filename),
        os.path.join(animations_dir, script_filename),
    ]

    script_path = None
    for path in search_paths:
        if os.path.exists(path):
            script_path = path
            print(f"Found animation script: {os.path.relpath(path, animations_dir)}")
            break

    if not script_path:
        raise FileNotFoundError(
            f"Animation script not found: {script_filename}\n"
            f"Searched in: {', '.join(search_paths)}"
        )

    spec = importlib.util.spec_from_file_location(f"animation_{animation_name}", script_path)
    script_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script_module)
    return script_module


def add_custom_animation(inputs, folder_id):
    animation_name = inputs.get("animation_name", "1")
    if isinstance(animation_name, (int, float)):
        animation_name = str(int(animation_name))
    else:
        animation_name = str(animation_name)

    print(f"Importing animation script for {animation_name}")

    script_dir = os.path.dirname(os.path.realpath(__file__))
    animations_dir = os.path.join(script_dir, "animations")

    animation_script = import_animation_script(animation_name, animations_dir)
    animation_script.add_custom_animation(inputs, folder_id)
