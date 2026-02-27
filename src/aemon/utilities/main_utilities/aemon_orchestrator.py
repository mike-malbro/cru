#!/usr/bin/env python3
"""
AEMON ORCHESTRATOR - Main Pipeline Coordinator

Coordinates the entire AEMON pipeline using the modular architecture.
Reads from model_inputs.json to determine which modules are active.
"""

import os
import sys
import logging
import json
from datetime import datetime
from pathlib import Path

# Add the src path for imports
src_path = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(src_path))

from aemon.utilities.main_utilities.aemon_logger import AemonLogger
from aemon.utilities.main_utilities.aemon_data_processor import AemonDataProcessor
from aemon.utilities.main_utilities.aemon_monitor import AemonMonitor
from aemon.core.account_manager import AccountManager

class AemonOrchestrator:
    """Main orchestrator for the AEMON pipeline"""
    
    def __init__(self, account_id: str = None):
        """
        Initialize the orchestrator with logging and configuration
        
        Args:
            account_id: Account identifier (e.g., 'aemon', 'cru'). If None, uses legacy mode
        """
        # Initialize account manager
        self.account_manager = AccountManager()
        self.account_id = account_id
        
        # Get account-specific paths or fall back to legacy
        if account_id:
            self.account_config = self.account_manager.get_account(account_id)
            if not self.account_config:
                raise ValueError(f"Account not found or disabled: {account_id}")
            self.account_paths = self.account_manager.get_account_paths(account_id)
        else:
            # Legacy mode - use default paths
            self.account_config = None
            self.account_paths = self.account_manager.get_legacy_paths()
        
        # Initialize logger with account-specific log directory
        log_dir = self.account_paths['log_dir']
        self.logger = AemonLogger(log_dir=str(log_dir), account_id=account_id).get_logger()
        
        # Initialize data processor with account-specific database
        video_queue_db = self.account_paths['video_queue_db']
        self.data_processor = AemonDataProcessor(
            video_queue_db=str(video_queue_db),
            model_inputs_path=str(self.account_paths.get('model_inputs')),
        )
        
        # Initialize monitoring system
        self.monitor = AemonMonitor(account_id=account_id, log_dir=str(self.account_paths['log_dir']))
        self.monitor.start_monitoring(interval_seconds=30)
        
        # Load module configuration
        self.module_config = self._load_module_config()
        
        # Initialize Google Drive Manager if enabled (lazy import to avoid requiring googleapiclient when disabled)
        self.gdrive_manager = None
        if self.module_config.get("google_drive", {}).get("enabled", False):
            try:
                from aemon.core.google_drive_manager import GoogleDriveManager
                from aemon.core.sheets.google_sheet_updater import get_credentials
                credentials = get_credentials()
                root_folder_name = self.module_config.get("google_drive", {}).get("root_folder_name", "AEMON_Outputs")
                self.gdrive_manager = GoogleDriveManager(account_id, credentials, root_folder_name)
                self.gdrive_manager.initialize_folder_structure()
                self.logger.info("🔗 Google Drive Manager initialized")
            except Exception as e:
                self.logger.warning(f"⚠️ Failed to initialize Google Drive Manager: {e}")
                self.gdrive_manager = None
        
        account_name = account_id if account_id else "legacy"
        self.logger.info("=" * 60)
        self.logger.info(f"🚀 AEMON ORCHESTRATOR INITIALIZED - Account: {account_name}")
        self.logger.info("=" * 60)
    
    def _load_module_config(self):
        """Load the module configuration for the current account."""
        config_path = self.account_paths.get('model_inputs', Path("model_inputs.json"))

        try:
            with open(config_path, "r") as f:
                config = json.load(f)
                self.logger.info(f"Loaded module configuration from {config_path}")
                return config
        except FileNotFoundError:
            self.logger.error(f"Module configuration not found at {config_path}")
        except Exception as e:
            self.logger.error(f"Failed to load module configuration from {config_path}: {e}")

        return {"modules": {}}
    
    def get_active_modules(self):
        """Get list of active modules from configuration"""
        active_modules = []
        for module_id, module_data in self.module_config.get("modules", {}).items():
            if module_data.get("active", False):
                active_modules.append(module_id)
        return active_modules
    
    def run_aemon_pipeline(self, csv_file_path=None):
        """Run the complete AEMON pipeline"""
        self.logger.info("🚀 Beginning Ultimate Pipeline Generation")
        
        # Start monitoring the pipeline
        with self.monitor.track_operation("aemon_pipeline") as pipeline_tracker:
            try:
                # Step 1: Load configurations
                self.logger.info("Step 1/5: Loading configurations")
                configurations = self.data_processor.load_configurations(csv_file_path)
                
                if not configurations:
                    self.logger.error("No configurations loaded")
                    return False
                
                # Apply archetype-specific audio functions
                from aemon.utilities.main_utilities.archetype_audio_functions import apply_archetype_audio
                
                # Apply archetype-specific content generation
                from aemon.utilities.main_utilities.archetype_content_functions import apply_archetype_content
                
                for config in configurations:
                    # Get audio_base_dir from config or use default
                    audio_base_dir = config.get("audio_base_dir", "/Users/michaelmaloney/Desktop/aemon/assets/music_library")
                    
                    # Apply archetype audio if applicable
                    if apply_archetype_audio(config, audio_base_dir, self.account_id):
                        self.logger.info(f"✅ Applied archetype audio for animation {config.get('animation_name', 'unknown')}")
                    
                    # Apply archetype content generation if applicable
                    if apply_archetype_content(config, self.account_id):
                        self.logger.info(f"✅ Applied archetype content for animation {config.get('animation_name', 'unknown')}")
                
                # Step 2: Process each configuration
                self.logger.info("Step 2/5: Processing configurations")
                success_count = 0
                
                for i, config in enumerate(configurations, 1):
                    self.logger.info("-" * 40)
                    self.logger.info(f"📋 Processing Configuration {i}/{len(configurations)}")
                    self.logger.info("-" * 40)
                    
                    self.logger.info(f"Configuration: {config.get('name', 'Unknown')}")
                    
                    # Step 3: Initialize Aemon Core
                    self.logger.info("🔧 Initializing Aemon Core for configuration {}".format(i))
                    
                    # Step 4: Execute 3D Pipeline
                    self.logger.info("🎬 Executing 3D Pipeline for configuration {}".format(i))
                    
                    # Monitor the animation and rendering process
                    with self.monitor.track_operation(f"animation_render_{i}") as render_tracker:
                        try:
                            # Import and run AnimationManager (proper animation routing)
                            print("🔍 DEBUG: About to import AnimationManager")
                            from aemon.core.animation import AnimationManager
                            print("🔍 DEBUG: Successfully imported AnimationManager")
                            
                            print("🔍 DEBUG: Creating AnimationManager instance")
                            animation_manager = AnimationManager(config)
                            print("🔍 DEBUG: Successfully created AnimationManager instance")
                            
                            # Add account_id to config for account-specific animation routing
                            if self.account_id:
                                config["account_id"] = self.account_id
                                print(f"🔍 DEBUG: aemon_orchestrator - Added account_id '{self.account_id}' to config")
                            else:
                                print(f"🔍 DEBUG: aemon_orchestrator - No account_id set (account_id is None)")
                            
                            print(f"🔍 DEBUG: aemon_orchestrator - config account_id: '{config.get('account_id')}'")
                            print("🔍 DEBUG: About to call AnimationManager.setup()")
                            animation_data = animation_manager.setup(config, {})
                            print("🔍 DEBUG: AnimationManager.setup() completed with data:", animation_data)
                            
                            # Step 5: Render the animation to video
                            print("🔍 DEBUG: About to import RenderManager")
                            from aemon.core.rendering import RenderManager
                            print("🔍 DEBUG: Successfully imported RenderManager")
                            
                            print("🔍 DEBUG: Creating RenderManager instance")
                            render_manager = RenderManager(config, account_id=self.account_id)
                            print("🔍 DEBUG: Successfully created RenderManager instance")
                            
                            print("🔍 DEBUG: About to call RenderManager.render()")
                            output_path = render_manager.render(animation_data)
                            print("🔍 DEBUG: RenderManager.render() completed with output:", output_path)
                            
                            # Set render metrics
                            render_tracker.set_render_time(render_manager.get_render_time() if hasattr(render_manager, 'get_render_time') else 0)
                            render_tracker.set_frame_count(config.get('end_frame', 120))
                            
                            # Step 6: Process video with audio
                            print("🔍 DEBUG: About to process video with audio")
                            final_output_path = self._process_video_with_audio(output_path, config)
                            print("🔍 DEBUG: Video processing completed with output:", final_output_path)
                            output_path = final_output_path
                            
                            # Step 6.5: Validate video style and grade
                            # NOTE: Validation now runs outside Blender in system Python context
                            # where cv2 and pytesseract are available. See main.py for implementation.
                            # if self.module_config.get("style_validation", {}).get("enabled", True):
                            #     self._validate_and_grade_video(output_path, config)
                            
                            # Step 6.5: Upload draft to Google Drive
                            if self.gdrive_manager and self.module_config.get("google_drive", {}).get("upload_drafts", False):
                                self._upload_draft_to_gdrive(output_path, config)
                            
                            # Step 7: Generate video metadata
                            print("🔍 DEBUG: About to generate video metadata")
                            self._generate_video_metadata(output_path, config)
                            print("🔍 DEBUG: Video metadata generated")

                            run_context = render_manager.get_last_run_context()
                            if run_context:
                                metadata_path = Path(output_path).parent / "video_metadata.json"
                                render_manager.update_run_metadata(
                                    status="completed",
                                    extra_metadata={
                                        "final_video_path": output_path,
                                        "metadata_path": str(metadata_path),
                                    },
                                )
                            
                            success = True
                            
                            if success and output_path:
                                self.logger.info("✅ Configuration {} processed successfully".format(i))
                                
                                # Step 7.5: Upload final to Google Drive
                                if self.gdrive_manager and self.module_config.get("google_drive", {}).get("upload_finals", False):
                                    self._upload_final_to_gdrive(output_path, config)
                                
                                # Step 8: Upload source files to Google Drive
                                if self.gdrive_manager and self.module_config.get("google_drive", {}).get("upload_source_files", False):
                                    self._upload_source_files_to_gdrive(config)
                                
                                # Step 9: Check if upload is required
                                if config.get("upload_required", False):
                                    self.logger.info("📤 Upload required for configuration {}".format(i))
                                    upload_success = self._upload_video(config, output_path)
                                    if upload_success:
                                        self.logger.info("✅ Configuration {} uploaded successfully".format(i))
                                        
                                        # Step 9.5: Upload to Google Drive uploaded folder
                                        if self.gdrive_manager and self.module_config.get("google_drive", {}).get("upload_uploaded_videos", False):
                                            youtube_url = self._get_youtube_url_from_upload(config)
                                            self._upload_uploaded_to_gdrive(output_path, youtube_url, config)
                                    else:
                                        self.logger.error("❌ Configuration {} upload failed".format(i))
                                else:
                                    self.logger.info("ℹ️ Upload not required for configuration {}".format(i))
                                
                                self.logger.info("✅ Configuration {} completed successfully".format(i))
                                success_count += 1
                            else:
                                self.logger.error("❌ Configuration {} failed at rendering".format(i))
                                
                        except Exception as e:
                            self.logger.error("❌ Error processing configuration {}: {}".format(i, e))
                            self.logger.error("❌ Traceback: {}".format(e))
                            import traceback
                            self.logger.error("❌ Traceback: {}".format(traceback.format_exc()))
                            self.logger.error("❌ Configuration {} failed".format(i))
                
                # Final summary
                self.logger.info("=" * 60)
                self.logger.info("🚀 AEMON ORCHESTRATOR COMPLETE")
                self.logger.info("=" * 60)
                
                # Archive the current run after successful completion
                if success_count > 0:
                    try:
                        from aemon.core.account_manager import AccountManager
                        account_manager = AccountManager()
                        account_paths = account_manager.get_account_paths(self.account_id or "aemon")
                        output_dir = account_paths.get("output_dir")
                        
                        if output_dir:
                            from aemon.utilities.main_utilities.output_manager import OutputDirectoryManager
                            output_manager = OutputDirectoryManager(output_dir, account_id=self.account_id)
                            archived_path = output_manager.archive_current_run()
                            if archived_path:
                                self.logger.info(f"📦 Archived current run to: {archived_path}")
                            else:
                                self.logger.info("ℹ️ No latest directory to archive")
                    except Exception as e:
                        self.logger.warning(f"⚠️ Failed to archive current run: {e}")
                
                if success_count == len(configurations):
                    self.logger.info("✅ All pipelines processed successfully")
                    return True
                else:
                    self.logger.warning("⚠️ {} of {} pipelines processed successfully".format(success_count, len(configurations)))
                    return success_count > 0
                    
            except Exception as e:
                self.logger.error("❌ Critical error in AEMON pipeline: {}".format(e))
                import traceback
                self.logger.error("❌ Traceback: {}".format(traceback.format_exc()))
                return False
    
    def get_monitoring_status(self):
        """Get current monitoring status and health"""
        return self.monitor.get_system_health()
    
    def get_performance_summary(self, hours: int = 24):
        """Get performance summary for the last N hours"""
        return self.monitor.get_performance_summary(hours)
    
    def export_monitoring_data(self, file_path: str = None):
        """Export monitoring data to JSON file"""
        return self.monitor.export_metrics(file_path)
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.monitor.stop_monitoring()
    
    def _process_video_with_audio(self, video_path, config):
        """Process video with audio to create animation_with_audio.mp4"""
        try:
            from pathlib import Path
            import shutil
            
            # Get the output directory from the video path
            output_dir = Path(video_path).parent
            final_video_path = output_dir / "animation_with_audio.mp4"
            
            # Check if audio file is specified
            audio_file_path = config.get('audio_file_path', '')
            
            if audio_file_path:
                print("🎵 Adding audio to video...")
                audio_result = self._add_audio_to_video(video_path, output_dir, config)
                if audio_result:
                    print(f"✅ Audio added successfully: {audio_result}")
                    return str(final_video_path)
                else:
                    print("⚠️ Audio addition failed, using original video")
                    # Copy original video to animation_with_audio.mp4
                    shutil.copy2(video_path, final_video_path)
                    print(f"📁 Created animation_with_audio.mp4 (no audio): {final_video_path}")
                    return str(final_video_path)
            else:
                print("ℹ️ No audio file specified, creating animation_with_audio.mp4 without audio")
                # Copy original video to animation_with_audio.mp4
                shutil.copy2(video_path, final_video_path)
                print(f"📁 Created animation_with_audio.mp4 (no audio): {final_video_path}")
                return str(final_video_path)
                
        except Exception as e:
            self.logger.error(f"Failed to process video with audio: {e}", exc_info=True)
            # Fallback: just copy the original video
            try:
                from pathlib import Path
                import shutil
                output_dir = Path(video_path).parent
                final_video_path = output_dir / "animation_with_audio.mp4"
                shutil.copy2(video_path, final_video_path)
                return str(final_video_path)
            except:
                return video_path

    def _add_audio_to_video(self, video_path, output_dir, config):
        """Add audio to the video using ffmpeg"""
        try:
            from pathlib import Path
            import subprocess
            
            # Get audio parameters from config
            audio_file_path = config.get('audio_file_path', '')
            audio_start_point = config.get('audio_start_point', 0)
            audio_base_dir = config.get('audio_base_dir', '/Users/michaelmaloney/Desktop/aemon/assets/music_library')
            
            if not audio_file_path:
                print("⚠️ No audio file specified")
                return None
            
            # Construct full audio path
            audio_full_path = Path(audio_base_dir) / audio_file_path
            
            if not audio_full_path.exists():
                print(f"❌ Audio file not found: {audio_full_path}")
                return None
            
            print(f"🎵 Audio file: {audio_full_path}")
            print(f"🎵 Audio start point: {audio_start_point} seconds")
            
            # Output video with audio
            final_video_path = output_dir / "animation_with_audio.mp4"
            
            # Use ffmpeg to combine video and audio
            if float(audio_start_point) == 0.0:
                cmd = [
                    'ffmpeg', '-y',  # Overwrite output file
                    '-i', str(video_path),  # Input video
                    '-i', str(audio_full_path),  # Input audio
                    '-c:v', 'copy',  # Copy video codec
                    '-c:a', 'aac',  # Audio codec
                    '-map', '0:v:0',  # Map video stream
                    '-map', '1:a:0',  # Map audio stream
                    '-shortest',  # End when shortest input ends
                    str(final_video_path)
                ]
            else:
                # For non-zero start point, extract audio segment starting at the specified time
                # First, get video duration using ffprobe
                duration_cmd = [
                    'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', 
                    '-of', 'default=noprint_wrappers=1:nokey=1', str(video_path)
                ]
                
                duration_result = subprocess.run(duration_cmd, capture_output=True, text=True)
                if duration_result.returncode != 0:
                    print(f"❌ Failed to get video duration: {duration_result.stderr}")
                    return None
                
                video_duration = float(duration_result.stdout.strip())
                print(f"📹 Video duration: {video_duration} seconds")
                
                # Create a temporary audio segment
                temp_audio_path = output_dir / "temp_audio_segment.m4a"
                
                # Extract audio segment starting at audio_start_point
                extract_cmd = [
                    'ffmpeg', '-y',
                    '-i', str(audio_full_path),
                    '-ss', str(audio_start_point),  # Start at specified time
                    '-t', str(video_duration),      # Duration matching video
                    '-vn',                          # Disable video (audio only)
                    '-map', '0:a:0',               # Map first audio stream from input 0
                    '-c:a', 'aac',                 # Convert to AAC
                    '-b:a', '192k',                # Audio bitrate
                    str(temp_audio_path)
                ]
                
                print(f"🎵 Extracting audio segment: {' '.join(extract_cmd)}")
                extract_result = subprocess.run(extract_cmd, capture_output=True, text=True)
                
                if extract_result.returncode != 0:
                    print(f"❌ Failed to extract audio segment: {extract_result.stderr}")
                    return None
                
                # Now combine video with the extracted audio segment
                cmd = [
                    'ffmpeg', '-y',  # Overwrite output file
                    '-i', str(video_path),  # Input video
                    '-i', str(temp_audio_path),  # Input extracted audio
                    '-c:v', 'copy',  # Copy video codec
                    '-c:a', 'aac',  # Audio codec
                    '-map', '0:v:0',  # Map video stream from first input
                    '-map', '1:a:0',  # Map audio stream from second input (extracted audio)
                    '-shortest',  # End when shortest input ends
                    str(final_video_path)
                ]
            
            print(f"🎵 Running ffmpeg command: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                file_size = final_video_path.stat().st_size
                print(f'✅ Video with audio created: {final_video_path} ({file_size} bytes)')
                
                # Clean up temporary audio file if it exists
                if audio_start_point != 0 and temp_audio_path.exists():
                    temp_audio_path.unlink()
                    print(f"🧹 Cleaned up temporary audio file: {temp_audio_path}")
                
                return str(final_video_path)
            else:
                print(f"❌ ffmpeg failed: {result.stderr}")
                return None
                
        except Exception as e:
            print(f"❌ Error adding audio to video: {e}")
            return None

    def _generate_video_metadata(self, video_path, config):
        """Generate video metadata file"""
        try:
            from pathlib import Path
            import json
            from datetime import datetime
            import bpy
            
            # Get the output directory from the video path
            output_dir = Path(video_path).parent
            metadata_path = output_dir / "video_metadata.json"
            
            # Get video file info
            video_size = Path(video_path).stat().st_size if Path(video_path).exists() else 0
            video_size_mb = round(video_size / (1024 * 1024), 2)
            
            # Get scene info from Blender
            scene = bpy.context.scene
            camera = bpy.context.scene.camera
            
            # Get all objects in the scene
            all_objects = [obj for obj in bpy.data.objects if not obj.name.startswith(('Camera', 'Light', 'Cube', 'Plane'))]
            
            # Create metadata with ALL inputs
            metadata = {
                "video_info": {
                    "filename": Path(video_path).name,
                    "filepath": str(video_path),
                    "filesize_mb": video_size_mb,
                    "resolution": f"{scene.render.resolution_x}x{scene.render.resolution_y}",
                    "frame_rate": scene.render.fps,
                    "total_frames": scene.frame_end - scene.frame_start + 1,
                    "render_engine": scene.render.engine,
                    "codec": "H264",
                    "format": "MPEG4"
                },
                "all_inputs": config,  # Include ALL configuration inputs
                "animation_config": {
                    "animation_name": config.get("animation_name", "unknown"),
                    "animation_file": config.get("animation_file", "unknown"),
                    "num_objects": config.get("num_objects", 0),
                    "end_frame": config.get("end_frame", 0),
                    "equation_chosen": config.get("equation_chosen", "unknown"),
                    "theta": config.get("theta", 0),
                    "thetacoefend": config.get("thetacoefend", 0),
                    "phi": config.get("phi", 0),
                    "phicoefend": config.get("phicoefend", 0),
                    "alpha": config.get("alpha", 0),
                    "alphacoefend": config.get("alphacoefend", 0),
                    "omega": config.get("omega", 0),
                    "omegacoefend": config.get("omegacoefend", 0),
                    "period": config.get("period", 0),
                    "revolutions": config.get("revolutions", 0),
                    "revolutionsend": config.get("revolutionsend", 0),
                    "desired_duration": config.get("desired_duration", 0),
                    "hue_exponent": config.get("hue_exponent", 0),
                    "hue_divisor": config.get("hue_divisor", 0),
                    "icosphere_scale": config.get("icosphere_scale", 0),
                    "icosphere_scale_start": config.get("icosphere_scale_start", 0),
                    "icosphere_scale_animation_plus": config.get("icosphere_scale_animation_plus", 0),
                    "sphere_distance": config.get("sphere_distance", 0),
                    "speed": config.get("speed", 0),
                    "wave_height": config.get("wave_height", 0),
                    "dominant_wave_period": config.get("dominant_wave_period", 0),
                    "average_wave_period": config.get("average_wave_period", 0),
                    "wave_period": config.get("wave_period", 0),
                    "color_equation": config.get("color_equation", "unknown"),
                    "hue_formula": config.get("hue_formula", "unknown"),
                    "color_formula": config.get("color_formula", "unknown"),
                    "t_formula": config.get("t_formula", "unknown"),
                    "x_formula": config.get("x_formula", "unknown"),
                    "y_formula": config.get("y_formula", "unknown"),
                    "z_formula": config.get("z_formula", "unknown")
                },
                "scene_info": {
                    "camera_location": str(camera.location) if camera else "unknown",
                    "camera_rotation": str(camera.rotation_euler) if camera else "unknown",
                    "total_objects": len(all_objects),
                    "object_names": [obj.name for obj in all_objects]
                },
                "render_settings": {
                    "samples": scene.cycles.samples if hasattr(scene, 'cycles') else 64,
                    "use_denoising": getattr(scene.cycles, 'use_denoising', False) if hasattr(scene, 'cycles') else False,
                    "film_transparent": scene.render.film_transparent
                },
                "timestamp": datetime.now().isoformat(),
                "aemon_version": "2.0"
            }
            
            # Save metadata
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2, default=str)
            
            print(f"📊 Generated video metadata: {metadata_path}")
            return str(metadata_path)
            
        except Exception as e:
            print(f"❌ Error generating video metadata: {e}")
            return None

    def _upload_video(self, config, video_path):
        """Upload video to YouTube if upload_required is True"""
        try:
            self.logger.info("📤 Starting video upload process...")
            
            # Import the upload functionality directly from the upload.py file
            import importlib.util
            spec = importlib.util.spec_from_file_location("upload", "/Users/michaelmaloney/Desktop/aemon/src/aemon/core/upload.py")
            upload_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(upload_module)
            UploadManager = upload_module.UploadManager
            
            # Create video content dictionary
            video_content = {
                'title': config.get('title', 'Aemon Generated Video'),
                'description': config.get('description', 'Generated by Aemon AI'),
                'keywords': config.get('keywords', 'aemon,ai,animation'),
                'end_frame': config.get('end_frame', 240),
                'desired_duration': config.get('desired_duration', 60)
            }
            
            # Create upload manager and upload
            upload_manager = UploadManager(config)
            success = upload_manager.upload(video_path, video_content)
            
            if success:
                self.logger.info("✅ Video uploaded successfully")
                return True
            else:
                self.logger.error("❌ Video upload failed")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Failed to upload video: {e}")
            import traceback
            self.logger.error(f"❌ Upload traceback: {traceback.format_exc()}")
            return False
    
    def _upload_draft_to_gdrive(self, video_path: str, config: dict):
        """Upload draft video to Google Drive drafts folder"""
        try:
            if not self.gdrive_manager:
                return False
            
            # Create metadata for draft
            metadata = self._create_upload_metadata(config, "draft", video_path)
            
            # Upload to drafts folder
            file_id = self.gdrive_manager.upload_draft(video_path, metadata)
            
            if file_id:
                self.logger.info(f"✅ Draft uploaded to Google Drive: {file_id}")
                return True
            else:
                self.logger.error("❌ Failed to upload draft to Google Drive")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error uploading draft to Google Drive: {e}")
            return False
    
    def _upload_final_to_gdrive(self, video_path: str, config: dict):
        """Upload final video to Google Drive final folder"""
        try:
            if not self.gdrive_manager:
                return False
            
            # Create metadata for final
            metadata = self._create_upload_metadata(config, "final", video_path)
            
            # Upload to final folder
            file_id = self.gdrive_manager.upload_final(video_path, metadata)
            
            if file_id:
                self.logger.info(f"✅ Final video uploaded to Google Drive: {file_id}")
                return True
            else:
                self.logger.error("❌ Failed to upload final to Google Drive")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error uploading final to Google Drive: {e}")
            return False
    
    def _upload_source_files_to_gdrive(self, config: dict):
        """Upload source files (.blend, .glb) to Google Drive source_files folder"""
        try:
            if not self.gdrive_manager:
                return False
            
            # Find source files in output directory
            output_dir = Path(config.get('output_dir', 'outputs'))
            blend_files = list(output_dir.glob('**/*.blend'))
            glb_files = list(output_dir.glob('**/*.glb'))
            
            blend_path = str(blend_files[0]) if blend_files else None
            glb_path = str(glb_files[0]) if glb_files else None
            
            if not blend_path and not glb_path:
                self.logger.warning("⚠️ No source files found to upload")
                return False
            
            # Create metadata for source files
            metadata = self._create_upload_metadata(config, "source_files")
            
            # Upload source files
            results = self.gdrive_manager.upload_source_files(blend_path, glb_path, metadata)
            
            if results.get("blend_id") or results.get("glb_id"):
                self.logger.info(f"✅ Source files uploaded to Google Drive: {results}")
                return True
            else:
                self.logger.error("❌ Failed to upload source files to Google Drive")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error uploading source files to Google Drive: {e}")
            return False
    
    def _upload_uploaded_to_gdrive(self, video_path: str, youtube_url: str, config: dict):
        """Upload final video to Google Drive uploaded folder with YouTube link"""
        try:
            if not self.gdrive_manager:
                return False
            
            # Create metadata for uploaded video
            metadata = self._create_upload_metadata(config, "uploaded", video_path)
            metadata.update({
                "youtube_url": youtube_url,
                "upload_status": "success"
            })
            
            # Upload to uploaded folder
            file_id = self.gdrive_manager.upload_to_uploaded(video_path, youtube_url, metadata)
            
            if file_id:
                self.logger.info(f"✅ Uploaded video saved to Google Drive: {file_id}")
                return True
            else:
                self.logger.error("❌ Failed to upload to Google Drive uploaded folder")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error uploading to Google Drive uploaded folder: {e}")
            return False
    
    def _create_upload_metadata(self, config: dict, file_type: str, file_path: str = None) -> dict:
        """Create comprehensive metadata for Google Drive uploads"""
        try:
            # Get file info if path provided
            file_size_mb = 0
            if file_path and os.path.exists(file_path):
                file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            
            # Create metadata
            metadata = {
                "timestamp": datetime.now().isoformat(),
                "account_id": self.account_id or "legacy",
                "animation_name": config.get("animation_name", "unknown"),
                "animation_type": config.get("animation_1_type", "unknown"),
                "end_frame": config.get("end_frame", 120),
                "render_engine": config.get("render_engine", "CYCLES"),
                "resolution": f"{config.get('resolution_x', 1920)}x{config.get('resolution_y', 1080)}",
                "fps": config.get("fps", 24),
                "file_type": file_type,
                "file_size_mb": round(file_size_mb, 2),
                "local_path": file_path,
                "status": file_type
            }
            
            return metadata
            
        except Exception as e:
            self.logger.error(f"❌ Error creating upload metadata: {e}")
            return {"timestamp": datetime.now().isoformat(), "file_type": file_type}
    
    def _get_youtube_url_from_upload(self, config: dict) -> str:
        """Extract YouTube URL from upload process (placeholder)"""
        # This would need to be implemented based on how the upload process returns the URL
        # For now, return a placeholder
        return "https://youtube.com/watch?v=placeholder"
    
    def _validate_and_grade_video(self, video_path: str, config: dict) -> None:
        """Validate video style and generate grade report"""
        # Get animation type early so it's available in exception handler
        animation_type = config.get("animation_name", "unknown")
        
        # Add comprehensive environment diagnostics
        self.logger.info("🔍 CV2 DEBUG: Starting video validation diagnostics")
        self.logger.info(f"🔍 CV2 DEBUG: Python executable: {sys.executable}")
        self.logger.info(f"🔍 CV2 DEBUG: Python version: {sys.version}")
        self.logger.info(f"🔍 CV2 DEBUG: Python path: {sys.path[:3]}...")  # First 3 entries
        
        # Check if we're in Blender context
        try:
            import bpy
            self.logger.info("🔍 CV2 DEBUG: Running in Blender context (bpy available)")
            self.logger.info(f"🔍 CV2 DEBUG: Blender version: {bpy.app.version_string}")
        except ImportError:
            self.logger.info("🔍 CV2 DEBUG: Running in system Python context (bpy not available)")
        
        # Test cv2 import with detailed error logging
        try:
            import cv2
            self.logger.info(f"🔍 CV2 DEBUG: cv2 successfully imported, version: {cv2.__version__}")
        except ImportError as e:
            self.logger.error(f"🔍 CV2 DEBUG: cv2 import failed: {e}")
            self.logger.error(f"🔍 CV2 DEBUG: Import error type: {type(e)}")
            self.logger.error(f"🔍 CV2 DEBUG: This indicates cv2 is not installed in current Python environment")
        
        try:
            self.logger.info("🎨 Validating video style...")
            
            # Import validation modules with detailed error handling
            try:
                self.logger.info("🔍 CV2 DEBUG: Attempting to import llama_style_validator...")
                from aemon.utilities.validation.llama_style_validator import validate_video_style
                self.logger.info("🔍 CV2 DEBUG: llama_style_validator imported successfully")
            except ImportError as e:
                self.logger.error(f"🔍 CV2 DEBUG: Failed to import llama_style_validator: {e}")
                raise
            
            try:
                self.logger.info("🔍 CV2 DEBUG: Attempting to import video_grader...")
                from aemon.utilities.validation.video_grader import calculate_video_grade, format_grade_report
                self.logger.info("🔍 CV2 DEBUG: video_grader imported successfully")
            except ImportError as e:
                self.logger.error(f"🔍 CV2 DEBUG: Failed to import video_grader: {e}")
                raise
            
            # Validate style
            validation_report = validate_video_style(video_path, animation_type)
            
            # Calculate grade
            grade_report = calculate_video_grade(validation_report)
            
            # Log grade report
            formatted_report = format_grade_report(grade_report, video_path)
            print(formatted_report)
            
            # Save report to output folder
            from pathlib import Path
            import json
            from datetime import datetime
            
            output_dir = Path(video_path).parent
            report_path = output_dir / "video_grade_report.json"
            
            report_data = {
                'validation': validation_report,
                'grade': grade_report,
                'timestamp': datetime.now().isoformat(),
                'video_path': str(video_path),
                'animation_type': animation_type
            }
            
            with open(report_path, 'w') as f:
                json.dump(report_data, f, indent=2)
            
            self.logger.info(f"📊 Video grade report saved to: {report_path}")
            
            # Log to file
            self.logger.info(f"Video Grade: {grade_report['grade']} ({grade_report['score']}/100)")
            if not grade_report['passes']:
                self.logger.warning(f"Video failed style validation with {len(grade_report['issues'])} issues")
                for issue in grade_report['issues']:
                    self.logger.warning(f"  - {issue}")
            
            # Check if we should fail the pipeline
            fail_on_f = self.module_config.get("style_validation", {}).get("fail_on_f_grade", False)
            minimum_grade = self.module_config.get("style_validation", {}).get("minimum_grade", "C")
            
            if fail_on_f and grade_report['grade'] == 'F':
                raise Exception(f"Video failed style validation with grade F. Pipeline stopped.")
            
            # Check minimum grade requirement
            grade_order = {'A': 5, 'B': 4, 'C': 3, 'D': 2, 'F': 1}
            if grade_order.get(grade_report['grade'], 0) < grade_order.get(minimum_grade, 3):
                self.logger.warning(f"Video grade {grade_report['grade']} below minimum requirement {minimum_grade}")
            
            # Store grade in metadata for later use
            if not hasattr(self, '_video_grades'):
                self._video_grades = {}
            self._video_grades[video_path] = grade_report
            
        except Exception as e:
            self.logger.error(f"❌ Style validation failed: {e}")
            self.logger.warning("⚠️ Continuing pipeline despite style validation failure")
            
            # Generate a basic report even when validation fails
            try:
                from pathlib import Path
                import json
                from datetime import datetime
                
                output_dir = Path(video_path).parent
                report_path = output_dir / "video_grade_report.json"
                
                # Create a basic failure report
                failure_report = {
                    'validation': {
                        'status': 'failed',
                        'error': str(e),
                        'frames_analyzed': 0,
                        'text_detected': False,
                        'orientation_correct': False,
                        'visibility_good': False,
                        'style_compliant': False
                    },
                    'grade': {
                        'grade': 'F',
                        'score': 0,
                        'passes': False,
                        'issues': [f"Validation failed: {e}"],
                        'recommendations': ["Fix validation dependencies", "Check video manually"]
                    },
                    'timestamp': datetime.now().isoformat(),
                    'video_path': str(video_path),
                    'animation_type': animation_type,
                    'validation_error': True
                }
                
                with open(report_path, 'w') as f:
                    json.dump(failure_report, f, indent=2)
                
                self.logger.info(f"📊 Failure report saved to: {report_path}")
                
            except Exception as report_error:
                self.logger.error(f"❌ Failed to save failure report: {report_error}")
