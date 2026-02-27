#render.py
import os
import bpy
import datetime

def render_output(output_dir=None):
    print("🎬 Starting render process...")
    
    # Check if bpy.context is available
    if not hasattr(bpy, 'context') or bpy.context is None or not hasattr(bpy.context, 'scene'):
        print("❌ bpy.context is not available, cannot render")
        return
    
    # Set the filepath for the render output
    if output_dir:
        render_filepath = os.path.abspath(os.path.join(output_dir, "render_output.mp4"))
    else:
        render_filepath = os.path.abspath(os.path.join(os.getcwd(), "render_output.mp4"))
    
    bpy.context.scene.render.filepath = render_filepath
    print(f"📁 Render output path: {render_filepath}")

    # Enable bloom effect when available (older Eevee API).
    print("✨ Configuring bloom effects...")
    eevee = getattr(bpy.context.scene, "eevee", None)
    if eevee and hasattr(eevee, "use_bloom"):
        eevee.use_bloom = True
        if hasattr(eevee, "bloom_threshold"):
            eevee.bloom_threshold = 0.95
        if hasattr(eevee, "bloom_intensity"):
            eevee.bloom_intensity = 1
        print("✅ Bloom enabled")
    else:
        print("ℹ️ Bloom not available in this Blender/Eevee version; skipping")

    # # Enable compositing and add a composite node
    # bpy.context.scene.use_nodes = True
    # tree = bpy.context.scene.node_tree
    # composite_node = tree.nodes.new(type="CompositorNodeComposite")

    # # Add a glare node to enhance the bloom effect
    # glare_node = tree.nodes.new(type="CompositorNodeGlare")
    # glare_node.inputs[1].default_value = 1.0
    # glare_node.inputs[2].default_value = 1.0
    # glare_node.inputs[3].default_value = 0.5
    # glare_node.inputs[4].default_value = 3
    # glare_node.location = (-300, 0)

    # # Connect the nodes
    # render_layers_node = tree.nodes["Render Layers"]
    # composite_node_input = composite_node.inputs["Image"]
    # tree.links.new(render_layers_node.outputs["Image"], glare_node.inputs[0])
    # tree.links.new(glare_node.outputs[0], composite_node_input)

    # Set active camera
    print("📷 Setting active camera...")
    bpy.context.scene.camera = bpy.data.objects['Camera']
    print(f"📹 Active camera: {bpy.context.scene.camera.name}")

    # Render the animation
    print("🎬 Starting animation render...")
    print(f"📊 Frame range: {bpy.context.scene.frame_start} to {bpy.context.scene.frame_end}")
    print(f"🎯 Render engine: {bpy.context.scene.render.engine}")
    print(f"📐 Resolution: {bpy.context.scene.render.resolution_x}x{bpy.context.scene.render.resolution_y}")
    
    bpy.ops.render.render(animation=True)
    print("✅ Animation render completed!")

    # Save the .blend file
    if output_dir:
        blend_filepath = os.path.abspath(os.path.join(output_dir, "aemon_debug.blend"))
    else:
        blend_filepath = os.path.abspath(os.path.join(os.getcwd(), "render_output.blend"))
    
    print(f"💾 Saving Blender file: {blend_filepath}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_filepath)
    print("✅ Blender file saved successfully!")
