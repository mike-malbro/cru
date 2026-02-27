#!/usr/bin/env python3
"""
Archetype Audio Functions - Per-Animation Audio Selection System

This module provides a registry system for archetype-specific audio selection functions.
Each animation archetype (identified by animation_name) can have its own audio selection
strategy (random file, random segment from specific file, fixed file, etc.).
"""

import random
import subprocess
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, Callable


# Registry mapping animation_name to audio selection functions
ARCHETYPE_AUDIO_FUNCTIONS: Dict[str, Callable] = {}


def get_audio_duration(audio_path: Path) -> float:
    """
    Get the duration of an audio file using ffprobe.
    
    Args:
        audio_path: Path to the audio file
        
    Returns:
        Duration in seconds, or 0.0 if unable to determine
    """
    try:
        duration_cmd = [
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(audio_path)
        ]
        
        result = subprocess.run(duration_cmd, capture_output=True, text=True)
        if result.returncode == 0:
            duration = float(result.stdout.strip())
            return duration
        else:
            print(f"⚠️ Failed to get audio duration: {result.stderr}")
            return 0.0
    except Exception as e:
        print(f"⚠️ Error getting audio duration: {e}")
        return 0.0


def select_random_segment(audio_file: str, video_duration: float, audio_base_dir: str) -> Tuple[str, float]:
    """
    Select a random segment from an audio file that fits the video duration.
    
    Args:
        audio_file: Filename of the audio file
        video_duration: Duration of the video in seconds
        audio_base_dir: Base directory where audio files are stored
        
    Returns:
        Tuple of (audio_file_path, random_start_point) or (audio_file, 0.0) if too short
    """
    audio_path = Path(audio_base_dir) / audio_file
    
    if not audio_path.exists():
        print(f"⚠️ Audio file not found: {audio_path}")
        return audio_file, 0.0
    
    audio_duration = get_audio_duration(audio_path)
    
    if audio_duration == 0.0:
        print(f"⚠️ Could not determine audio duration, using from start")
        return audio_file, 0.0
    
    # Ensure we have enough audio for the video
    if audio_duration < video_duration:
        print(f"⚠️ Audio duration ({audio_duration}s) is shorter than video ({video_duration}s), using from start")
        return audio_file, 0.0
    
    # Calculate valid start range (leave 5 second buffer)
    max_start = max(0, audio_duration - video_duration - 5.0)
    
    if max_start <= 0:
        # Not enough room for randomness, use from start
        return audio_file, 0.0
    
    random_start = random.uniform(0.0, max_start)
    print(f"🎵 Selected random segment: {audio_file} starting at {random_start:.2f}s (audio duration: {audio_duration:.2f}s, video: {video_duration:.2f}s)")
    
    return audio_file, random_start


def cru_audio_function(config: Dict[str, Any], audio_base_dir: str) -> Tuple[str, float]:
    """
    CRU-specific audio function that uses a default audio file with random segment selection.
    
    Args:
        config: Configuration dictionary containing:
            - cru_default_audio_file: The audio file to use for all CRU animations
            - desired_duration: Video duration in seconds
            - end_frame: End frame (alternative to desired_duration)
            - fps: Frames per second (used with end_frame)
        audio_base_dir: Base directory where audio files are stored
        
    Returns:
        Tuple of (audio_file_path, random_start_point)
    """
    cru_audio_file = config.get('cru_default_audio_file', '')
    
    if not cru_audio_file:
        print("⚠️ No cru_default_audio_file specified in config, falling back to default")
        return None, 0.0
    
    # Calculate video duration
    desired_duration = config.get('desired_duration', 0)
    
    if desired_duration > 0:
        video_duration = float(desired_duration)
    else:
        # Calculate from end_frame and fps
        end_frame = config.get('end_frame', 0)
        fps = config.get('fps', 24)
        if end_frame > 0 and fps > 0:
            video_duration = float(end_frame) / float(fps)
        else:
            print("⚠️ Could not determine video duration, using default 30 seconds")
            video_duration = 30.0
    
    # Use random segment selection
    return select_random_segment(cru_audio_file, video_duration, audio_base_dir)


def aemon_audio_function(config: Dict[str, Any], audio_base_dir: str) -> Tuple[str, float]:
    """
    AEMON-specific audio function that uses a default audio file with random segment selection.
    
    Args:
        config: Configuration dictionary containing:
            - aemon_default_audio_file: The audio file to use for all AEMON animations
            - desired_duration: Video duration in seconds
            - end_frame: End frame (alternative to desired_duration)
            - fps: Frames per second (used with end_frame)
        audio_base_dir: Base directory where audio files are stored
        
    Returns:
        Tuple of (audio_file_path, random_start_point)
    """
    aemon_audio_file = config.get('aemon_default_audio_file', '')
    
    if not aemon_audio_file:
        print("⚠️ No aemon_default_audio_file specified in config, falling back to default")
        return None, 0.0
    
    # Calculate video duration
    desired_duration = config.get('desired_duration', 0)
    
    if desired_duration > 0:
        video_duration = float(desired_duration)
    else:
        # Calculate from end_frame and fps
        end_frame = config.get('end_frame', 0)
        fps = config.get('fps', 24)
        if end_frame > 0 and fps > 0:
            video_duration = float(end_frame) / float(fps)
        else:
            print("⚠️ Could not determine video duration, using default 30 seconds")
            video_duration = 30.0
    
    # Use random segment selection
    return select_random_segment(aemon_audio_file, video_duration, audio_base_dir)


def register_archetype_audio(animation_name: str, audio_func: Callable) -> None:
    """
    Register an audio selection function for a specific animation archetype.
    
    Args:
        animation_name: Animation identifier (e.g., "1", "4", "5")
        audio_func: Function that takes (config, audio_base_dir) and returns (audio_file_path, audio_start_point)
    """
    ARCHETYPE_AUDIO_FUNCTIONS[str(animation_name)] = audio_func
    print(f"📝 Registered audio function for animation: {animation_name}")


def get_archetype_audio_function(animation_name: str) -> Optional[Callable]:
    """
    Get the audio selection function for a specific animation archetype.
    
    Args:
        animation_name: Animation identifier
        
    Returns:
        Audio selection function or None if not registered
    """
    return ARCHETYPE_AUDIO_FUNCTIONS.get(str(animation_name))


def apply_archetype_audio(config: Dict[str, Any], audio_base_dir: str, account_id: Optional[str] = None) -> bool:
    """
    Apply archetype-specific audio selection to a configuration.
    
    Only applies if audio_file_path is empty or not set, allowing manual override.
    
    Args:
        config: Configuration dictionary that will be updated with audio_file_path and audio_start_point
        audio_base_dir: Base directory where audio files are stored
        account_id: Optional account identifier (e.g., "cru") for account-specific behavior
        
    Returns:
        True if audio was applied, False otherwise
    """
    animation_name = config.get('animation_name')
    
    if not animation_name:
        return False
    
    # Check if this account should use CRU audio function FIRST (overrides any existing audio)
    if account_id == "cru" and config.get('cru_default_audio_file'):
        existing_audio = config.get('audio_file_path', '').strip()
        if existing_audio:
            print(f"🔄 Overriding existing audio '{existing_audio}' with CRU default audio")
        
        print(f"🎵 Using CRU audio function for animation {animation_name}")
        audio_file, start_point = cru_audio_function(config, audio_base_dir)
        
        if audio_file:
            config['audio_file_path'] = audio_file
            config['audio_start_point'] = start_point
            print(f"✅ CRU audio applied: {audio_file} starting at {start_point:.2f}s")
            return True
        else:
            print(f"⚠️ CRU audio function returned no audio file")
            return False
    
    # Check if this account should use AEMON audio function (overrides any existing audio)
    if account_id == "aemon" and config.get('aemon_default_audio_file'):
        existing_audio = config.get('audio_file_path', '').strip()
        if existing_audio:
            print(f"🔄 Overriding existing audio '{existing_audio}' with AEMON default audio")
        
        print(f"🎵 Using AEMON audio function for animation {animation_name}")
        audio_file, start_point = aemon_audio_function(config, audio_base_dir)
        
        if audio_file:
            config['audio_file_path'] = audio_file
            config['audio_start_point'] = start_point
            print(f"✅ AEMON audio applied: {audio_file} starting at {start_point:.2f}s")
            return True
        else:
            print(f"⚠️ AEMON audio function returned no audio file")
            return False
    
    # Only apply if audio_file_path is not already set (allows manual override)
    existing_audio = config.get('audio_file_path', '').strip()
    if existing_audio:
        print(f"ℹ️ Audio file already specified: {existing_audio}, skipping archetype audio")
        return False
    
    # Check for archetype-specific function
    audio_func = get_archetype_audio_function(animation_name)
    
    if audio_func:
        print(f"🎵 Using archetype audio function for animation {animation_name}")
        audio_file, start_point = audio_func(config, audio_base_dir)
        
        if audio_file:
            config['audio_file_path'] = audio_file
            config['audio_start_point'] = start_point
            print(f"✅ Archetype audio applied: {audio_file} starting at {start_point:.2f}s")
            return True
    
    # No archetype-specific function found
    return False


# Initialize: Register CRU audio function for common CRU animations
# This will be called during import to set up default registrations
def _initialize_default_registrations():
    """Initialize default audio function registrations"""
    # CRU animations will use cru_audio_function if cru_default_audio_file is set
    # No explicit registration needed - handled by apply_archetype_audio with account_id check
    pass

# Initialize on import
_initialize_default_registrations()

