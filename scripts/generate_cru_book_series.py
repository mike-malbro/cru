#!/usr/bin/env python3
"""
Generate CRU Book Series Videos

Reads book_series_content.json and generates test videos for the CRU book series.
Each episode is rendered sequentially with upload_required set to false.
"""

import json
import subprocess
import time
import sys
from pathlib import Path
from typing import Dict, Any


def load_series_config(config_path: str) -> Dict[str, Any]:
    """Load book series configuration."""
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def update_model_inputs(episode: Dict[str, Any], model_inputs_path: str) -> None:
    """Update model_inputs.json with episode content."""
    with open(model_inputs_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # Update animation configuration
    config["animation_name"] = episode["animation_name"]
    config["animation_6_text_mode"] = episode["text_mode"]
    config["animation_6_tier_1_text"] = episode["tier_1"]
    config["animation_6_tier_2_text"] = episode["tier_2"]
    config["animation_6_tier_3_text"] = episode["tier_3"]
    
    # Update timing
    timing = episode["timing"]
    config["animation_6_tier_1_start_frame"] = timing["tier_1_start"]
    config["animation_6_tier_1_visible_frame"] = timing["tier_1_visible"]
    config["animation_6_tier_2_start_frame"] = timing["tier_2_start"]
    config["animation_6_tier_2_visible_frame"] = timing["tier_2_visible"]
    config["animation_6_tier_3_start_frame"] = timing["tier_3_start"]
    config["animation_6_tier_3_visible_frame"] = timing["tier_3_visible"]
    
    # Ensure upload is disabled for test series
    config["upload_required"] = False
    config["modules"]["youtube_upload"]["upload_required"] = False
    config["modules"]["youtube_upload"]["active"] = False
    
    # Update YouTube metadata (even though upload is disabled)
    if "youtube_metadata" in episode:
        metadata = episode["youtube_metadata"]
        config["modules"]["youtube_upload"]["title"] = metadata.get("title", "")
        config["modules"]["youtube_upload"]["description"] = metadata.get("description", "")
        config["modules"]["youtube_upload"]["keywords"] = metadata.get("keywords", "")
    
    # Save updated config
    with open(model_inputs_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"   ✅ Updated model_inputs.json for episode {episode['episode_number']}")


def run_animation_pipeline(project_root: str) -> bool:
    """Run the animation pipeline (main.py)."""
    print("   🎬 Starting animation pipeline...")
    
    try:
        result = subprocess.run(
            ["python3", "main.py"],
            cwd=project_root,
            capture_output=False,
            text=True,
            timeout=3600  # 1 hour timeout per video
        )
        
        if result.returncode == 0:
            print("   ✅ Animation pipeline completed successfully")
            return True
        else:
            print(f"   ❌ Animation pipeline failed with exit code {result.returncode}")
            return False
            
    except subprocess.TimeoutExpired:
        print("   ⏱️ Animation pipeline timed out (exceeded 1 hour)")
        return False
    except Exception as e:
        print(f"   ❌ Error running animation pipeline: {e}")
        return False


def generate_series(series_config_path: str, project_root: str) -> None:
    """Generate all episodes in the series."""
    print("🎬 CRU Book Series Generator - TEST SERIES")
    print("=" * 60)
    
    # Load series configuration
    series_data = load_series_config(series_config_path)
    episodes = series_data["episodes"]
    
    print(f"📚 Series: {series_data['series_name']}")
    print(f"📹 Episodes to generate: {len(episodes)}")
    print(f"📤 Upload required: {series_data.get('upload_required', False)}")
    print()
    
    model_inputs_path = Path(project_root) / "config" / "accounts" / "cru" / "model_inputs.json"
    
    if not model_inputs_path.exists():
        print(f"❌ Error: model_inputs.json not found at {model_inputs_path}")
        sys.exit(1)
    
    # Generate each episode
    successful = 0
    failed = 0
    
    for i, episode in enumerate(episodes, 1):
        print(f"\n{'=' * 60}")
        print(f"Episode {i}/{len(episodes)}: {episode['chapter']}")
        print(f"Tier 1: {episode['tier_1'][:60]}...")
        print(f"Tier 2: {episode['tier_2'][:60]}...")
        print(f"Tier 3: {episode['tier_3'][:60]}...")
        print(f"{'=' * 60}")
        
        # Update configuration
        update_model_inputs(episode, str(model_inputs_path))
        
        # Run animation pipeline
        start_time = time.time()
        success = run_animation_pipeline(project_root)
        elapsed = time.time() - start_time
        
        if success:
            successful += 1
            print(f"   ✅ Episode {i} completed in {elapsed/60:.1f} minutes")
        else:
            failed += 1
            print(f"   ❌ Episode {i} failed after {elapsed/60:.1f} minutes")
        
        # Wait a bit before next episode
        if i < len(episodes):
            print(f"   ⏳ Waiting 5 seconds before next episode...")
            time.sleep(5)
    
    # Summary
    print(f"\n{'=' * 60}")
    print("📊 SERIES GENERATION SUMMARY")
    print(f"{'=' * 60}")
    print(f"✅ Successful: {successful}/{len(episodes)}")
    print(f"❌ Failed: {failed}/{len(episodes)}")
    print(f"📁 Videos saved to: {Path(project_root) / 'outputs' / 'cru' / 'latest'}")
    print(f"{'=' * 60}")


def main():
    """Main function."""
    project_root = "/Users/michaelmaloney/Desktop/aemon"
    series_config_path = project_root + "/config/accounts/cru/book_series_content.json"
    
    if not Path(series_config_path).exists():
        print(f"❌ Error: Series config not found at {series_config_path}")
        print("   Run parse_book_content.py first to generate the config")
        sys.exit(1)
    
    generate_series(series_config_path, project_root)


if __name__ == "__main__":
    main()

