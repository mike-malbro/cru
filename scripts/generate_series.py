#!/usr/bin/env python3
"""
Generate CRU Video Series

Reads series content JSON files and renders videos using the Blender pipeline.
Each episode is rendered sequentially with configurable upload settings.

Usage:
    python scripts/generate_series.py
    python scripts/generate_series.py --series config/accounts/cru/chapter_1_series.json
    python scripts/generate_series.py --episode 1
    python scripts/generate_series.py --list
"""

import json
import subprocess
import time
import sys
import argparse
import logging
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config" / "accounts" / "cru"
MODEL_INPUTS_PATH = CONFIG_DIR / "model_inputs.json"
OUTPUTS_DIR = PROJECT_ROOT / "outputs" / "cru"
LOGS_DIR = PROJECT_ROOT / "logs" / "cru"

# Ensure logs directory exists
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Configure verbose logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / "generate_series.log", mode='a'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_series_config(series_path: str) -> Dict[str, Any]:
    """
    Load series configuration from JSON file.
    
    Args:
        series_path: Path to series JSON file
        
    Returns:
        Series configuration dictionary
    """
    path = Path(series_path)
    if not path.exists():
        raise FileNotFoundError(f"Series config not found: {series_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    logger.info(f"📂 Loaded series config: {series_path}")
    logger.debug(f"   Series name: {data.get('series_name', 'Unknown')}")
    logger.debug(f"   Chapter: {data.get('chapter', 'Unknown')}")
    logger.debug(f"   Episodes: {len(data.get('episodes', []))}")
    
    return data


def load_model_inputs() -> Dict[str, Any]:
    """
    Load current model inputs configuration.
    
    Returns:
        Model inputs dictionary
    """
    if not MODEL_INPUTS_PATH.exists():
        raise FileNotFoundError(f"model_inputs.json not found: {MODEL_INPUTS_PATH}")
    
    with open(MODEL_INPUTS_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_model_inputs(config: Dict[str, Any]) -> None:
    """
    Save model inputs configuration.
    
    Args:
        config: Model inputs dictionary
    """
    with open(MODEL_INPUTS_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    logger.debug(f"   💾 Saved model_inputs.json")


def update_model_inputs_for_episode(episode: Dict[str, Any]) -> None:
    """
    Update model_inputs.json with episode content.
    
    Args:
        episode: Episode configuration dictionary
    """
    config = load_model_inputs()
    
    # Update animation configuration
    config["animation_name"] = episode.get("animation_name", "6")
    config["animation_6_text_mode"] = episode.get("text_mode", "three_tier")
    config["animation_6_tier_1_text"] = episode.get("tier_1", "")
    config["animation_6_tier_2_text"] = episode.get("tier_2", "")
    config["animation_6_tier_3_text"] = episode.get("tier_3", "")
    
    # Update timing
    timing = episode.get("timing", {})
    config["animation_6_tier_1_start_frame"] = timing.get("tier_1_start", 60)
    config["animation_6_tier_1_visible_frame"] = timing.get("tier_1_visible", 180)
    config["animation_6_tier_2_start_frame"] = timing.get("tier_2_start", 240)
    config["animation_6_tier_2_visible_frame"] = timing.get("tier_2_visible", 360)
    config["animation_6_tier_3_start_frame"] = timing.get("tier_3_start", 420)
    config["animation_6_tier_3_visible_frame"] = timing.get("tier_3_visible", 540)
    
    # Set upload based on series config (default: disabled for local rendering)
    config["upload_required"] = False
    config["modules"]["youtube_upload"]["upload_required"] = False
    config["modules"]["youtube_upload"]["active"] = False
    
    # Update YouTube metadata
    if "youtube_metadata" in episode:
        metadata = episode["youtube_metadata"]
        config["modules"]["youtube_upload"]["title"] = metadata.get("title", "")
        config["modules"]["youtube_upload"]["description"] = metadata.get("description", "")
        config["modules"]["youtube_upload"]["keywords"] = metadata.get("keywords", "")
    
    save_model_inputs(config)
    
    logger.info(f"   ✅ Updated model_inputs.json for episode {episode.get('episode_number', '?')}")
    logger.debug(f"      Tier 1: {episode.get('tier_1', '')}")
    logger.debug(f"      Tier 2: {episode.get('tier_2', '')}")
    logger.debug(f"      Tier 3: {episode.get('tier_3', '')}")


def run_blender_pipeline() -> bool:
    """
    Run the Blender animation pipeline (main.py).
    
    Returns:
        True if successful, False otherwise
    """
    logger.info("   🎬 Starting Blender pipeline...")
    
    try:
        result = subprocess.run(
            ["python3", "main.py"],
            cwd=str(PROJECT_ROOT),
            capture_output=False,
            text=True,
            timeout=3600  # 1 hour timeout per video
        )
        
        if result.returncode == 0:
            logger.info("   ✅ Blender pipeline completed successfully")
            return True
        else:
            logger.error(f"   ❌ Blender pipeline failed with exit code {result.returncode}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error("   ⏱️ Blender pipeline timed out (exceeded 1 hour)")
        return False
    except Exception as e:
        logger.error(f"   ❌ Error running Blender pipeline: {e}")
        return False


def organize_output(episode: Dict[str, Any], series_name: str) -> Optional[str]:
    """
    Organize output file into series folder structure.
    
    Args:
        episode: Episode configuration
        series_name: Name of the series
        
    Returns:
        Path to organized output file, or None if failed
    """
    # Find latest output
    latest_dir = OUTPUTS_DIR / "latest"
    if not latest_dir.exists():
        logger.warning("   ⚠️ No latest output directory found")
        return None
    
    # Find video file in latest directory
    video_files = list(latest_dir.glob("*.mp4"))
    if not video_files:
        logger.warning("   ⚠️ No video files found in latest output")
        return None
    
    latest_video = max(video_files, key=lambda x: x.stat().st_mtime)
    
    # Create series output directory
    safe_series_name = series_name.replace(" ", "_").replace("/", "-")
    series_dir = OUTPUTS_DIR / safe_series_name
    series_dir.mkdir(parents=True, exist_ok=True)
    
    # Create organized filename
    episode_num = episode.get("episode_number", 0)
    topic = episode.get("topic", "video").replace(" ", "_").replace("/", "-")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_filename = f"ep{episode_num:02d}_{topic}_{timestamp}.mp4"
    
    # Copy to organized location
    dest_path = series_dir / new_filename
    shutil.copy2(latest_video, dest_path)
    
    logger.info(f"   📁 Organized output: {dest_path}")
    return str(dest_path)


def generate_episode(episode: Dict[str, Any], series_name: str) -> bool:
    """
    Generate a single episode.
    
    Args:
        episode: Episode configuration
        series_name: Name of the series
        
    Returns:
        True if successful, False otherwise
    """
    episode_num = episode.get("episode_number", 0)
    topic = episode.get("topic", "Unknown")
    
    logger.info(f"\n{'=' * 60}")
    logger.info(f"📹 Episode {episode_num}: {topic}")
    logger.info(f"{'=' * 60}")
    logger.info(f"   Tier 1: {episode.get('tier_1', '')}")
    logger.info(f"   Tier 2: {episode.get('tier_2', '')}")
    logger.info(f"   Tier 3: {episode.get('tier_3', '')}")
    
    # Update configuration
    update_model_inputs_for_episode(episode)
    
    # Run pipeline
    start_time = time.time()
    success = run_blender_pipeline()
    elapsed = time.time() - start_time
    
    if success:
        logger.info(f"   ✅ Episode {episode_num} rendered in {elapsed/60:.1f} minutes")
        organize_output(episode, series_name)
        return True
    else:
        logger.error(f"   ❌ Episode {episode_num} failed after {elapsed/60:.1f} minutes")
        return False


def generate_series(
    series_path: str,
    episode_filter: Optional[int] = None,
    start_from: Optional[int] = None
) -> None:
    """
    Generate all episodes in a series.
    
    Args:
        series_path: Path to series JSON file
        episode_filter: Specific episode number to generate (optional)
        start_from: Episode number to start from (optional)
    """
    series_data = load_series_config(series_path)
    episodes = series_data.get("episodes", [])
    series_name = series_data.get("series_name", "Video Series")
    
    logger.info("\n" + "=" * 60)
    logger.info("🎬 CRU VIDEO SERIES GENERATOR")
    logger.info("=" * 60)
    logger.info(f"📚 Series: {series_name}")
    logger.info(f"📖 Chapter: {series_data.get('chapter', 'Unknown')}")
    logger.info(f"📹 Total episodes: {len(episodes)}")
    logger.info(f"📤 Upload required: {series_data.get('upload_required', False)}")
    
    # Filter episodes
    if episode_filter is not None:
        episodes = [ep for ep in episodes if ep.get("episode_number") == episode_filter]
        if not episodes:
            logger.error(f"❌ Episode {episode_filter} not found in series")
            return
        logger.info(f"🎯 Generating single episode: {episode_filter}")
    elif start_from is not None:
        episodes = [ep for ep in episodes if ep.get("episode_number", 0) >= start_from]
        logger.info(f"🎯 Starting from episode: {start_from}")
    
    logger.info(f"📹 Episodes to generate: {len(episodes)}")
    
    # Generate each episode
    successful = 0
    failed = 0
    
    for i, episode in enumerate(episodes, 1):
        success = generate_episode(episode, series_name)
        
        if success:
            successful += 1
        else:
            failed += 1
        
        # Wait between episodes (except for last one)
        if i < len(episodes):
            wait_time = 5
            logger.info(f"   ⏳ Waiting {wait_time} seconds before next episode...")
            time.sleep(wait_time)
    
    # Summary
    logger.info(f"\n{'=' * 60}")
    logger.info("📊 SERIES GENERATION SUMMARY")
    logger.info(f"{'=' * 60}")
    logger.info(f"✅ Successful: {successful}/{len(episodes)}")
    logger.info(f"❌ Failed: {failed}/{len(episodes)}")
    
    # Output locations
    safe_series_name = series_name.replace(" ", "_").replace("/", "-")
    logger.info(f"📁 Series folder: {OUTPUTS_DIR / safe_series_name}")
    logger.info(f"📁 Latest output: {OUTPUTS_DIR / 'latest'}")
    logger.info(f"{'=' * 60}")


def list_episodes(series_path: str) -> None:
    """
    List all episodes in a series.
    
    Args:
        series_path: Path to series JSON file
    """
    series_data = load_series_config(series_path)
    episodes = series_data.get("episodes", [])
    
    print(f"\n📚 {series_data.get('series_name', 'Video Series')}")
    print(f"📖 {series_data.get('chapter', 'Unknown')}")
    print(f"\n{'Ep':<4} {'Topic':<35} {'Tier 1':<20}")
    print("-" * 60)
    
    for episode in episodes:
        ep_num = episode.get("episode_number", 0)
        topic = episode.get("topic", "Unknown")[:34]
        tier_1 = episode.get("tier_1", "")[:19]
        print(f"{ep_num:<4} {topic:<35} {tier_1:<20}")
    
    print(f"\nTotal: {len(episodes)} episodes")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate CRU video series")
    parser.add_argument(
        "--series",
        type=str,
        default=str(CONFIG_DIR / "chapter_1_series.json"),
        help="Path to series JSON file"
    )
    parser.add_argument(
        "--episode",
        type=int,
        default=None,
        help="Generate specific episode number only"
    )
    parser.add_argument(
        "--start-from",
        type=int,
        default=None,
        help="Start from specific episode number"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List episodes without generating"
    )
    
    args = parser.parse_args()
    
    try:
        if args.list:
            list_episodes(args.series)
        else:
            generate_series(
                series_path=args.series,
                episode_filter=args.episode,
                start_from=args.start_from
            )
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n⚠️ Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

