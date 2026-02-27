import csv
import json
import os
import random
import sqlite3
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
from . import audio_selector

class AemonDataProcessor:
    """Simple data processor for Aemon configurations"""
    
    def __init__(self, video_queue_db: str = None, model_inputs_path: Optional[str] = None):
        """
        Initialize the data processor with account-specific database
        
        Args:
            video_queue_db: Path to account-specific video queue database. If None, uses legacy path
            model_inputs_path: Optional path to account-specific model inputs configuration
        """
        if video_queue_db:
            self.video_queue_db = Path(video_queue_db)
        else:
            # Legacy mode - use default database path
            self.video_queue_db = Path("config/video_queue.db")
        
        # Ensure database directory exists
        self.video_queue_db.parent.mkdir(parents=True, exist_ok=True)

        if model_inputs_path:
            self.model_inputs_path = Path(model_inputs_path)
        else:
            self.model_inputs_path = Path("model_inputs.json")
    
    def _get_random_audio_from_sheet(self, audio_base_dir: str = None) -> Tuple[str, float]:
        """
        Randomly select an audio track from mikes_audio Google Sheet.
        Audio is always fetched from the sheet as the source of truth, even in local dev mode.
        Only selects tracks that actually exist in the local audio_base_dir.
        
        Args:
            audio_base_dir: Base directory for audio files. Defaults to assets/music.
            
        Returns:
            Tuple of (audio_file_path, audio_start_point) or (None, 0.0) if no tracks available.
        """
        if audio_base_dir is None:
            audio_base_dir = "/Users/michaelmaloney/Desktop/aemon/assets/music"
        
        try:
            # Fetch audio library from mikes_audio Google Sheet
            audio_tracks = audio_selector.fetch_audio_library()
            
            if not audio_tracks:
                print("⚠️ No audio tracks found in mikes_audio sheet")
                return None, 0.0
            
            # Get list of available local files
            audio_dir = Path(audio_base_dir)
            if not audio_dir.exists():
                print(f"⚠️ Audio directory not found: {audio_dir}")
                return None, 0.0
            
            local_files = {f.name.lower(): f.name for f in audio_dir.glob("*.mp3")}
            
            if not local_files:
                print(f"⚠️ No MP3 files found in {audio_dir}")
                return None, 0.0
            
            # ONLY use tracks that are in mikes_audio sheet AND exist locally
            # Sheet is source of truth - we only use what Mike has curated
            available_tracks = []
            
            for track in audio_tracks:
                sheet_filename = track.get('filename', '').strip()
                if not sheet_filename:
                    continue
                
                sheet_lower = sheet_filename.lower().strip()
                
                # Check if this sheet track exists locally (exact match first)
                local_match = None
                if sheet_lower in local_files:
                    local_match = local_files[sheet_lower]
                else:
                            # Try partial matching for sheet filenames like "audio.122-lalaslowed.mp3"
                            # Look for local files that contain the meaningful part after "audio.XXX-"
                            if sheet_filename.startswith("audio.") and "-" in sheet_filename:
                                # Extract the meaningful part: "audio.122-lalaslowed.mp3" -> "lalaslowed"
                                meaningful_part = sheet_filename.split("-", 1)[1].replace(".mp3", "").lower()
                                
                                for local_lower, local_actual in local_files.items():
                                    if meaningful_part in local_lower:
                                        local_match = local_actual
                                        break
                            
                            # If still no match, try normalized matching as fallback
                            if not local_match:
                                sheet_normalized = ''.join(c.lower() if c.isalnum() or c == ' ' else ' ' for c in sheet_filename).strip()
                                sheet_normalized = ' '.join(sheet_normalized.split())

                                for local_lower, local_actual in local_files.items():
                                    local_normalized = ''.join(c.lower() if c.isalnum() or c == ' ' else ' ' for c in local_actual).strip()
                                    local_normalized = ' '.join(local_normalized.split())

                                    # Normalized match
                                    if sheet_normalized == local_normalized:
                                        local_match = local_actual
                                        break

                                    # Substantial overlap check (70%+ match)
                                    if len(sheet_normalized) > 10 and len(local_normalized) > 10:
                                        shorter = min(len(sheet_normalized), len(local_normalized))
                                        longer = max(len(sheet_normalized), len(local_normalized))
                                        if sheet_normalized in local_normalized or local_normalized in sheet_normalized:
                                            overlap = shorter / longer if longer > 0 else 0
                                            if overlap >= 0.7:
                                                local_match = local_actual
                                                break
                
                # Only add if we found a local match
                if local_match:
                    available_tracks.append({
                        'filename': local_match,
                        'start_point': float(track.get('start_point', 0.0)),
                        'description': track.get('description', sheet_filename),
                        'sheet_filename': sheet_filename
                    })
            
                if not available_tracks:
                    print(f"⚠️ No mikes_audio sheet tracks found in local folder: {audio_dir}")
                    print(f"   Sheet has {len(audio_tracks)} tracks")
                    print(f"   Local folder has: {', '.join(local_files.values())}")
                    print(f"\n   💡 Fallback: Using random local file for development")
                    
                    # Fallback: use any local file with random start point
                    if local_files:
                        random_local_file = random.choice(list(local_files.values()))
                        print(f"🎵 Fallback selection: {random_local_file}")
                        return random_local_file, 0.0
                    else:
                        return None, 0.0
            
            print(f"✅ Found {len(available_tracks)} tracks from mikes_audio sheet that exist locally")
            
            # Randomly select from sheet tracks that exist locally
            selected_track = random.choice(available_tracks)
            print(f"🎵 Randomly selected from mikes_audio sheet: {selected_track.get('description', '')}")
            print(f"   Sheet entry: {selected_track['sheet_filename']}")
            print(f"   Local file: {selected_track['filename']}")
            print(f"   Start point: {selected_track['start_point']} seconds (from mikes_audio sheet)")
            
            return selected_track['filename'], selected_track['start_point']
            
        except Exception as e:
            print(f"⚠️ Error fetching audio from mikes_audio sheet: {e}")
            import traceback
            traceback.print_exc()
            return None, 0.0
    
    def process_csv_data(self, csv_file_path: str) -> List[Dict[str, Any]]:
        """Process CSV data into aemon configurations"""
        configs = []
        
        try:
            with open(csv_file_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    # Convert row to config format
                    config = self._csv_row_to_config(row)
                    configs.append(config)
                    
        except Exception as e:
            print(f"Error processing CSV: {e}")
            # Return default config if CSV fails
            configs = [self._create_default_config()]
            
        return configs
    
    def _csv_row_to_config(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """Convert CSV row to aemon configuration"""
        config = {}
        
        # Map CSV columns to config keys
        column_mapping = {
            'Video#-': 'video_number',
            'title': 'title',
            'description': 'description',
            'keywords': 'keywords',
            'message_to_the_world': 'message_to_the_world',
            'Equation Chosen': 'equation_chosen',
            'theta': 'theta',
            'phi': 'phi',
            'alpha': 'alpha',
            'omega': 'omega',
            'end_frame': 'end_frame',
            'num_objects': 'num_objects',
            'period': 'period',
            'revolutions': 'revolutions',
            'audio_file_path': 'audio_file_path',
            'audio_start_point': 'audio_start_point',
            'Color Equation': 'color_equation',
            'hue_exponent': 'hue_exponent',
            'hue_divisor': 'hue_divisor',
            'icosphere_scale': 'icosphere_scale',
            'icosphere_scale_start': 'icosphere_scale_start',
            'icosphere_scale_animation_plus': 'icosphere_scale_animation_plus',
            'camera_location': 'camera_location',
            'camera_rotation': 'camera_rotation',
            'render_engine': 'render_engine',
            'resolution_x': 'resolution_x',
            'resolution_y': 'resolution_y',
            'scene_wolrd_background': 'scene_wolrd_background',
            'sphere_distance': 'sphere_distance',
        }
        
        for csv_col, config_key in column_mapping.items():
            if csv_col in row and row[csv_col]:
                try:
                    # Try to convert to float if it's a number
                    value = row[csv_col]
                    if value.replace('.', '').replace('-', '').isdigit():
                        config[config_key] = float(value)
                    else:
                        config[config_key] = value
                except:
                    config[config_key] = row[csv_col]
        
        # Add default values for missing keys
        default_config = self._create_default_config()
        for key, value in default_config.items():
            if key not in config:
                config[key] = value
        
        return config
    
    def _create_default_config(self) -> Dict[str, Any]:
        """Create a default aemon configuration"""
        config = {
            "aemon_id": "aemon_test_01",
            "account": "aemon",
            "type": "main",
            "comments": "Test Configuration with Multiple Objects",
            "status": "pending",
            "video_number": "1",
            
            # Upload settings
            "upload_required": False,
            "upload_blend": False,
            "glb_required": False,
            
            # Content settings
            "title": "Aemon Test - Multiple Mathematical Objects",
            "description": "Generated by Aemon - Advanced Engine for Mathematical Object Networks",
            "keywords": "aemon, 3d animation, blender python, mathematical art",
            "message_to_the_world": "Made with Aemon - The Ultimate 3D Pipeline",
            
            # Mathematical parameters
            "equation_chosen": "EQ01- the sphere",
            "t_formula": "(period * revolutions * frame) / num_objects",
            "x_formula": "alpha * math.sin(omega * t) * math.cos(theta * t)",
            "y_formula": "alpha * math.sin(omega * t) * math.sin(theta * t)",
            "z_formula": "alpha * math.cos(omega * t)",
            
            # Animation selection
            "icosphere_animation_name": 13.1,  # Default to icosphere animation 13.1
            
            # Animation parameters - More interesting values
            "theta": 12.0,
            "thetacoefend": 12.0,
            "phi": 5.0,
            "phicoefend": 5.0,
            "alpha": 8.0,
            "alphacoefend": 8.0,
            "omega": 6.0,
            "omegacoefend": 6.0,
            
            # Frame and object settings - Multiple objects
            "end_frame": 240,
            "num_objects": 166,
            "end_render_buffer": 10,
            "period": 6.283185307,
            "revolutions": 2.0,
            "revolutionsend": 2.0,
            "desired_duration": 10.0,
            
            # Audio settings - Randomly select from Mike's favorites if available
            "audio_file": "",
            "audio_file_path": "",
            "audio_start_point": 0.0,
            "audio_base_dir": "/Users/michaelmaloney/Desktop/aemon/assets/music",
            
            # Color system
            "color_equation": "color.001-Sinosoisial Distance",
            "hue_formula": "distance ** hue_exponent / hue_divisor",
            "color_formula": "colorsys.hsv_to_rgb(hue, 1.0, 1.0",
            "hue_exponent": 1.5,
            "hue_divisor": 5.0,
            
            # Object settings - More dynamic scaling
            "icosphere_scale": 3.0,
            "icosphere_scale_start": 0.5,
            "icosphere_scale_animation_plus": 0.001,
            
            # Camera settings
            "camera_location": "(0, -80, 0)",
            "camera_rotation": "(1.5708, 0, 0)",
            
            # Render settings
            "render_engine": "BLENDER_EEVEE",
            "render_type": "01_YT_SHORTS",
            "resolution_x": 1080,
            "resolution_y": 1920,
            "render_image_settings": "FFMPEG",
            "render_image_settings_color_mode": "RGB",
            "render_ffmpeg_format": "MPEG4",
            "render_film_transparent": True,
            "scene_wolrd_background": "(0, 0, 0, 0)",
            "end_render_buffer": 5,
            
            # File paths
            "input_file": "aemon_test_output.mp4",
            "output_file": "aemon_test_with_music.mp4",
            "upload_file": "aemon_test_with_music.mp4",
            "reversed_video_path": "aemon_test_reversed.mp4",
            
            # Messages
            "message_1": "what is i told\nI created \nthe world's most advanced \nblender python script ",
            "message_2": "ai enabled \n3d asset generation\nsocial meida automation ",
            "message_3": "Aemon - The Ultimate 3D Pipeline",
            
            # Additional parameters
            "cube_size": 5.0,
            "circle_points": 125,
            "edge_points": 6,
            "cycles": 3,
            "buffer_zone": 0,
            "sphere_distance": 12.0,
            "speed": 1.5,
            "wave_height": 2.0,
            "dominant_wave_period": 20.0,
            "average_wave_period": 25.0,
            "wave_period": 20.0,
            "station_id": "int(44065)",
        }
        
        # Audio always fetched from mikes_audio sheet, even in local dev
        audio_base_dir = config.get("audio_base_dir", "/Users/michaelmaloney/Desktop/aemon/assets/music")
        selected_audio, audio_start = self._get_random_audio_from_sheet(audio_base_dir)
        if selected_audio:
            config["audio_file_path"] = selected_audio
            config["audio_start_point"] = audio_start
        
        return config
    
    def _convert_google_sheet_to_config(self, google_sheet_data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert Google Sheets data to aemon configuration format"""
        config = {}
        
        print(f"🔍 Google Sheets data keys: {list(google_sheet_data.keys())}")
        print(f"🔍 Looking for audio_start_point in: {google_sheet_data}")
        
        # Map Google Sheets columns to config keys
        column_mapping = {
            'Video#-': 'video_number',
            'title': 'title',
            'description': 'description',
            'keywords': 'keywords',
            'message_to_the_world': 'message_to_the_world',
            'Equation Chosen': 'equation_chosen',
            'theta': 'theta',
            'phi': 'phi',
            'alpha': 'alpha',
            'omega': 'omega',
            'end_frame': 'end_frame',
            'num_objects': 'num_objects',
            'period': 'period',
            'revolutions': 'revolutions',
            'audio_file_path': 'audio_file_path',
            'audio_start_point': 'audio_start_point',
            'Color Equation': 'color_equation',
            'color_name': 'color_name',  # Important missing field - will be converted to integer
            'hue_exponent': 'hue_exponent',
            'hue_divisor': 'hue_divisor',
            'icosphere_scale': 'icosphere_scale',
            'icosphere_scale_start': 'icosphere_scale_start',
            'icosphere_scale_animation_plus': 'icosphere_scale_animation_plus',
            'camera_location': 'camera_location',
            'camera_rotation': 'camera_rotation',
            'render_engine': 'render_engine',
            'resolution_x': 'resolution_x',
            'resolution_y': 'resolution_y',
            'scene_wolrd_background': 'scene_wolrd_background',
            'sphere_distance': 'sphere_distance',
            'wireframe_modifier': 'wireframe_modifier',  # Important missing field
            'animation_name': 'animation_name',  # Important missing field
            'icosphere_animation_name': 'icosphere_animation_name',  # Important missing field
            'upload_required': 'upload_required',  # Will be converted to boolean
            'Status': 'status',
        }
        
        for sheet_col, config_key in column_mapping.items():
            if sheet_col in google_sheet_data and google_sheet_data[sheet_col]:
                try:
                    value = google_sheet_data[sheet_col]
                    
                    # Skip #N/A values
                    if value == '#N/A' or value == '':
                        continue
                    
                    # Try to convert to float if it's a number
                    if isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit():
                        config[config_key] = float(value)
                    else:
                        config[config_key] = value
                except:
                    # Skip problematic values
                    continue
        
        # Handle animation file selection based on Google Sheets data
        if 'icosphere_animation_name' in config:
            try:
                # Keep the original decimal format (e.g., 13.1 -> icosphere_animation_13.1)
                animation_name = str(config['icosphere_animation_name'])
                config['animation_file'] = f"icosphere_animation_{animation_name}"
            except (ValueError, TypeError):
                config['animation_file'] = "icosphere_animation_1"
        else:
            config['animation_file'] = "icosphere_animation_1"
        
        # Handle color name conversion based on Google Sheets data
        if 'color_name' in config:
            try:
                # Convert decimal to integer for file naming
                color_num = int(float(config['color_name']))
                config['color_name'] = color_num
                print(f"🎨 Color name converted to: {color_num}")
            except (ValueError, TypeError):
                config['color_name'] = 1
                print(f"⚠️ Color name conversion failed, using default: 1")
        else:
            config['color_name'] = 1
            print(f"⚠️ No color name found, using default: 1")
        
        # Handle hue exponent and divisor
        if 'hue_exponent' in config:
            try:
                config['hue_exponent'] = int(float(config['hue_exponent']))
                print(f"🎨 Hue exponent converted to: {config['hue_exponent']}")
            except (ValueError, TypeError):
                config['hue_exponent'] = 1
                print(f"⚠️ Hue exponent conversion failed, using default: 1")
        else:
            config['hue_exponent'] = 1
            print(f"⚠️ No hue exponent found, using default: 1")
            
        if 'hue_divisor' in config:
            try:
                config['hue_divisor'] = int(float(config['hue_divisor']))
                print(f"🎨 Hue divisor converted to: {config['hue_divisor']}")
            except (ValueError, TypeError):
                config['hue_divisor'] = 6
                print(f"⚠️ Hue divisor conversion failed, using default: 6")
        else:
            config['hue_divisor'] = 6
            print(f"⚠️ No hue divisor found, using default: 6")
        
        # Handle upload_required conversion
        if 'upload_required' in config:
            # Convert string to boolean
            upload_value = config['upload_required']
            if isinstance(upload_value, str):
                config['upload_required'] = upload_value.upper() == "TRUE"
            elif isinstance(upload_value, bool):
                config['upload_required'] = upload_value
            else:
                config['upload_required'] = False
        else:
            config['color_name'] = 1
        
        # Add default values for missing keys
        default_config = self._create_default_config()
        for key, value in default_config.items():
            if key not in config:
                config[key] = value
        
        # Ensure critical numeric fields have valid values
        try:
            if 'end_frame' in config and (config['end_frame'] == '#N/A' or config['end_frame'] == ''):
                config['end_frame'] = 240
                print(f"⚠️ end_frame was #N/A, using default: 240")
        except:
            config['end_frame'] = 240
            print(f"⚠️ end_frame conversion failed, using default: 240")
            
        try:
            if 'num_objects' in config and (config['num_objects'] == '#N/A' or config['num_objects'] == ''):
                config['num_objects'] = 166
                print(f"⚠️ num_objects was #N/A, using default: 166")
        except:
            config['num_objects'] = 166
            print(f"⚠️ num_objects conversion failed, using default: 166")
        
        print(f"🎨 Final color configuration: color_name={config.get('color_name', 'NOT SET')}, hue_exponent={config.get('hue_exponent', 'NOT SET')}, hue_divisor={config.get('hue_divisor', 'NOT SET')}")
        
        return config
    
    def save_aemon_configs(self, configs: List[Dict[str, Any]], json_file_path: str):
        """Save aemon configurations to JSON file"""
        try:
            with open(json_file_path, 'w', encoding='utf-8') as file:
                json.dump(configs, file, indent=2, ensure_ascii=False)
            print(f"✅ Saved {len(configs)} configurations to {json_file_path}")
        except Exception as e:
            print(f"❌ Error saving configurations: {e}")
    
    def load_aemon_configs(self, json_file_path: str) -> List[Dict[str, Any]]:
        """Load aemon configurations from JSON file"""
        try:
            with open(json_file_path, 'r', encoding='utf-8') as file:
                configs = json.load(file)
            print(f"✅ Loaded {len(configs)} configurations from {json_file_path}")
            return configs
        except Exception as e:
            print(f"❌ Error loading configurations: {e}")
            return [self._create_default_config()]
    
    def load_configurations(self, csv_file_path: str = None) -> List[Dict[str, Any]]:
        """Load configurations from Google Sheets or return default"""
        print("🔍 LOAD_CONFIGURATIONS METHOD CALLED!")
        try:
            local_config: Optional[Dict[str, Any]] = None
            config_path = self.model_inputs_path

            # Check if we should use local configuration only (for testing)
            if config_path.exists():
                with open(config_path, 'r') as f:
                    local_config = json.load(f)
                    # Check if Google Sheets is disabled in config
                    if not local_config.get("modules", {}).get("google_sheets", {}).get("enabled", True):
                        print("🧪 Google Sheets disabled - using local configuration")
                        print("📊 Audio always fetched from mikes_audio sheet, even in local dev")
                        
                        # If audio_file_path is empty, randomly select from mikes_audio sheet
                        # Audio always fetched from sheet as source of truth
                        # BUT: Skip if cru_default_audio_file or aemon_default_audio_file is set (will be handled by archetype audio function)
                        audio_file_path = local_config.get("audio_file_path", "")
                        cru_default_audio = local_config.get("cru_default_audio_file", "")
                        aemon_default_audio = local_config.get("aemon_default_audio_file", "")
                        
                        if not audio_file_path or audio_file_path.strip() == "":
                            # Skip audio selection if cru_default_audio_file or aemon_default_audio_file is set (archetype audio will handle it)
                            if not cru_default_audio and not aemon_default_audio:
                                audio_base_dir = local_config.get("audio_base_dir", "/Users/michaelmaloney/Desktop/aemon/assets/music")
                                selected_audio, audio_start = self._get_random_audio_from_sheet(audio_base_dir)
                                if selected_audio:
                                    local_config["audio_file_path"] = selected_audio
                                    local_config["audio_start_point"] = audio_start
                                    print(f"✅ Updated config with random audio selection from mikes_audio sheet")
                            else:
                                if cru_default_audio:
                                    print(f"ℹ️ cru_default_audio_file is set, skipping Google Sheet audio selection (will use archetype audio function)")
                                if aemon_default_audio:
                                    print(f"ℹ️ aemon_default_audio_file is set, skipping Google Sheet audio selection (will use archetype audio function)")
                        
                        # Extract YouTube upload settings from modules.youtube_upload to root level
                        # This ensures the orchestrator can find upload_required, title, description, keywords
                        youtube_upload_config = local_config.get("modules", {}).get("youtube_upload", {})
                        if youtube_upload_config:
                            if "upload_required" in youtube_upload_config:
                                local_config["upload_required"] = youtube_upload_config["upload_required"]
                            if "title" in youtube_upload_config:
                                local_config["title"] = youtube_upload_config["title"]
                            if "description" in youtube_upload_config:
                                local_config["description"] = youtube_upload_config["description"]
                            if "keywords" in youtube_upload_config:
                                local_config["keywords"] = youtube_upload_config["keywords"]
                        
                        return [local_config]
            
            # Try to fetch from Google Sheets first
            print("📊 Attempting to fetch configurations from Google Sheets...")
            
            try:
                print("🔍 Importing sheet_to_inputs...")
                from aemon.core.sheets.inputs_multi import sheet_to_inputs
                print("✅ Successfully imported sheet_to_inputs")
                
                # Use the sheet URL and worksheet from configuration (fallback to defaults if missing)
                sheet_url = (local_config or {}).get(
                    "google_sheets_url",
                    "https://docs.google.com/spreadsheets/d/18W7yywtayUD6mwQFweN_vlkjj7Q3EVSazfFCLOc8Um8/edit#gid=1601358942",
                )
                worksheet_name = (local_config or {}).get("google_sheets_worksheet", "03_Videos")
                
                print(f"🔍 Fetching from Google Sheets: {sheet_url}")
                print(f"🔍 Worksheet: {worksheet_name}")
                
                # Fetch the latest row from Google Sheets
                print("🔍 Calling sheet_to_inputs...")
                try:
                    google_sheet_config = sheet_to_inputs(sheet_url, worksheet_name)
                    print(f"🔍 sheet_to_inputs returned: {type(google_sheet_config)}")
                    print(f"🔍 sheet_to_inputs result: {google_sheet_config}")
                except Exception as e:
                    print(f"❌ sheet_to_inputs failed with error: {e}")
                    import traceback
                    traceback.print_exc()
                    raise
                
                print(f"🔍 Raw Google Sheets data: {google_sheet_config}")
                print(f"🔍 Status from Google Sheets: {google_sheet_config.get('Status', 'NOT FOUND')}")
                print(f"🔍 Upload required from Google Sheets: {google_sheet_config.get('upload_required', 'NOT FOUND')}")
                print(f"🔍 Wireframe modifier from Google Sheets: {google_sheet_config.get('wireframe_modifier', 'NOT FOUND')}")
                
                # Force use Google Sheets data if available, regardless of status
                if google_sheet_config:
                    print(f"✅ Found configuration from Google Sheets: {google_sheet_config.get('Video#-', 'Unknown')}")
                    print(f"📊 Google Sheets data keys: {list(google_sheet_config.keys())}")
                    print(f"🎵 Audio file from Google Sheets: {google_sheet_config.get('audio_file_path', 'NOT FOUND')}")
                    print(f"🎵 Audio start point from Google Sheets: {google_sheet_config.get('audio_start_point', 'NOT FOUND')}")
                    print(f"🎨 Hue exponent from Google Sheets: {google_sheet_config.get('hue_exponent', 'NOT FOUND')}")
                    print(f"🎨 Hue divisor from Google Sheets: {google_sheet_config.get('hue_divisor', 'NOT FOUND')}")
                    
                    # Convert Google Sheets data to our config format
                    config = self._convert_google_sheet_to_config(google_sheet_config)
                    print(f"🔍 Converted config: {config}")
                    return [config]
                else:
                    print("ℹ️ No data found in Google Sheets, using default")
                    return [self._create_default_config()]
                    
            except ImportError as e:
                print(f"⚠️ Google Sheets integration not available: {e}")
                print("🔧 Creating default aemon configuration for testing")
                return [self._create_default_config()]
            except Exception as e:
                print(f"⚠️ Error fetching from Google Sheets: {e}")
                import traceback
                traceback.print_exc()
                print("🔧 Creating default aemon configuration for testing")
                return [self._create_default_config()]
                
        except Exception as e:
            print(f"Error loading configurations: {e}")
            import traceback
            traceback.print_exc()
            return [self._create_default_config()]
