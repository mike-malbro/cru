# camera_animations/camera_1.py
import bpy

# Function to add the camera animation
def add_camera_animation(inputs):
    end_frame = int(inputs["end_frame"])

    # Get the camera object in the scene
    camera = bpy.context.scene.objects.get("Camera")
    if not camera:
        print("Camera not found in the scene.")
        return

    half_frame = end_frame // 2

    # Insert the initial keyframe for camera location
    camera.location = (-6.25, -18.5, 17)
    camera.keyframe_insert(data_path="location", frame=0)

    # Insert keyframe at half_frame to zoom in
    camera.location = (-6.25, -10.5, 17)
    camera.keyframe_insert(data_path="location", frame=(int(.25*end_frame)))

    # Insert keyframe at half_frame to zoom in
    camera.location = (0, -10, 1.5)
    camera.keyframe_insert(data_path="location", frame=half_frame)

    # Insert final keyframe to return the camera to the initial position
    camera.location = (0, -60, 0)
    camera.keyframe_insert(data_path="location", frame=end_frame)

    # Use Bezier interpolation for smooth transitions
    if camera.animation_data and camera.animation_data.action:
        for fcurve in camera.animation_data.action.fcurves:
            for keyframe in fcurve.keyframe_points:
                keyframe.interpolation = 'BEZIER'

    print(f"Camera animation added with {end_frame} frames.")
