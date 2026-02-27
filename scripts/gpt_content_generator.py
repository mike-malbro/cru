#!/usr/bin/env python3
"""
GPT Content Generator for CRU Video Series

Reads prompts.json and generates 3-tier video content using OpenAI API.
Outputs to chapter series JSON files for the rendering pipeline.

Usage:
    python scripts/gpt_content_generator.py
    python scripts/gpt_content_generator.py --prompts config/accounts/cru/prompts.json
    python scripts/gpt_content_generator.py --dry-run
"""

import json
import os
import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Try to load dotenv
try:
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")
except ImportError:
    pass

# Try to import OpenAI
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️  OpenAI not installed. Run: pip install openai")


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(PROJECT_ROOT / "logs" / "cru" / "gpt_generator.log", mode='a'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class GPTContentGenerator:
    """Generate video content using OpenAI GPT models."""
    
    def __init__(self, prompts_path: str, dry_run: bool = False):
        """
        Initialize the generator.
        
        Args:
            prompts_path: Path to prompts.json file
            dry_run: If True, skip API calls and use placeholder content
        """
        self.prompts_path = Path(prompts_path)
        self.dry_run = dry_run
        self.prompts_data: Optional[Dict[str, Any]] = None
        self.client: Optional[OpenAI] = None
        
        # Load prompts
        self._load_prompts()
        
        # Initialize OpenAI client if not dry run
        if not self.dry_run:
            self._init_openai()
    
    def _load_prompts(self) -> None:
        """Load prompts from JSON file."""
        if not self.prompts_path.exists():
            raise FileNotFoundError(f"Prompts file not found: {self.prompts_path}")
        
        with open(self.prompts_path, 'r', encoding='utf-8') as f:
            self.prompts_data = json.load(f)
        
        logger.info(f"📂 Loaded prompts from: {self.prompts_path}")
        logger.info(f"   Series: {self.prompts_data.get('series_name', 'Unknown')}")
        logger.info(f"   Videos: {len(self.prompts_data.get('videos', []))}")
    
    def _init_openai(self) -> None:
        """Initialize OpenAI client."""
        if not OPENAI_AVAILABLE:
            logger.warning("⚠️  OpenAI not available - will use placeholder content")
            self.dry_run = True
            return
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("⚠️  OPENAI_API_KEY not found in environment - will use placeholder content")
            self.dry_run = True
            return
        
        self.client = OpenAI(api_key=api_key)
        logger.info("✅ OpenAI client initialized")
    
    def _build_prompt(self, video: Dict[str, Any]) -> str:
        """
        Build the prompt for GPT to generate video content.
        
        Args:
            video: Video configuration from prompts.json
            
        Returns:
            Formatted prompt string
        """
        key_points = video.get("key_points", [])
        key_points_str = "\n".join(f"- {point}" for point in key_points) if key_points else "None provided"
        
        prompt = f"""Generate 3-tier text content for a short inspirational video.

Topic: {video.get('topic', 'Mindset')}
Context: {video.get('context', '')}
Tone: {video.get('tone', 'inspiring')}
Key Points to incorporate:
{key_points_str}

Generate exactly 3 tiers of text:
- Tier 1 (MAIN CONCEPT): 1-4 words, bold and impactful
- Tier 2 (SUPPORTING MESSAGE): 5-12 words, expands on the concept
- Tier 3 (KEY TAKEAWAY): 8-15 words, actionable or memorable closing

Respond in this exact JSON format:
{{
    "tier_1": "Your tier 1 text here",
    "tier_2": "Your tier 2 text here",
    "tier_3": "Your tier 3 text here"
}}"""
        
        return prompt
    
    def _generate_content_gpt(self, video: Dict[str, Any]) -> Dict[str, str]:
        """
        Generate content using GPT API.
        
        Args:
            video: Video configuration
            
        Returns:
            Dictionary with tier_1, tier_2, tier_3 content
        """
        gpt_config = self.prompts_data.get("gpt_config", {})
        model = gpt_config.get("model", "gpt-4")
        temperature = gpt_config.get("temperature", 0.7)
        system_prompt = gpt_config.get("system_prompt", "You are a content writer for inspirational videos.")
        
        user_prompt = self._build_prompt(video)
        
        logger.info(f"   🤖 Calling {model}...")
        
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=300
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON response
            # Handle potential markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            result = json.loads(content)
            
            logger.info(f"   ✅ Generated content successfully")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"   ❌ Failed to parse GPT response: {e}")
            logger.error(f"   Raw response: {content}")
            return self._generate_placeholder(video)
        except Exception as e:
            logger.error(f"   ❌ GPT API error: {e}")
            return self._generate_placeholder(video)
    
    def _generate_placeholder(self, video: Dict[str, Any]) -> Dict[str, str]:
        """
        Generate placeholder content when GPT is unavailable.
        
        Args:
            video: Video configuration
            
        Returns:
            Dictionary with placeholder tier content
        """
        topic = video.get("topic", "Mindset")
        context = video.get("context", "")
        
        # Create meaningful placeholders based on topic
        words = topic.split()
        tier_1 = words[0] if words else "Mindset"
        tier_2 = context[:60] if context else f"Understanding {topic.lower()}"
        tier_3 = f"Start your {topic.lower()} journey today."
        
        return {
            "tier_1": tier_1,
            "tier_2": tier_2,
            "tier_3": tier_3
        }
    
    def generate_all(self) -> List[Dict[str, Any]]:
        """
        Generate content for all videos in the prompts file.
        
        Returns:
            List of episode dictionaries with generated content
        """
        videos = self.prompts_data.get("videos", [])
        episodes = []
        
        logger.info(f"\n🎬 Generating content for {len(videos)} videos...")
        logger.info(f"   Mode: {'DRY RUN (placeholders)' if self.dry_run else 'GPT API'}")
        
        for video in videos:
            video_num = video.get("video_number", 0)
            topic = video.get("topic", "Unknown")
            
            logger.info(f"\n📹 Video {video_num}: {topic}")
            
            if self.dry_run:
                content = self._generate_placeholder(video)
                logger.info(f"   📝 Using placeholder content")
            else:
                content = self._generate_content_gpt(video)
            
            # Build episode config
            episode = {
                "episode_number": video_num,
                "topic": topic,
                "tier_1": content.get("tier_1", ""),
                "tier_2": content.get("tier_2", ""),
                "tier_3": content.get("tier_3", ""),
                "animation_name": "6",
                "text_mode": "three_tier",
                "timing": {
                    "tier_1_start": 60,
                    "tier_1_visible": 180,
                    "tier_2_start": 240,
                    "tier_2_visible": 360,
                    "tier_3_start": 420,
                    "tier_3_visible": 540
                },
                "youtube_metadata": {
                    "title": f"{self.prompts_data.get('series_name', 'Series')} - {topic}",
                    "description": f"{topic}\n\n{content.get('tier_1', '')}\n{content.get('tier_2', '')}\n{content.get('tier_3', '')}",
                    "keywords": f"{topic.lower()}, mindset, personal development, cru"
                }
            }
            
            episodes.append(episode)
            
            logger.info(f"   Tier 1: {content.get('tier_1', '')}")
            logger.info(f"   Tier 2: {content.get('tier_2', '')}")
            logger.info(f"   Tier 3: {content.get('tier_3', '')}")
        
        return episodes
    
    def save_series_content(self, episodes: List[Dict[str, Any]], output_path: Optional[str] = None) -> str:
        """
        Save generated content to series JSON file.
        
        Args:
            episodes: List of episode dictionaries
            output_path: Optional output path (defaults to chapter_1_series.json)
            
        Returns:
            Path to saved file
        """
        if output_path is None:
            output_path = self.prompts_path.parent / "chapter_1_series.json"
        else:
            output_path = Path(output_path)
        
        series_data = {
            "series_name": self.prompts_data.get("series_name", "Video Series"),
            "chapter": self.prompts_data.get("chapter", "Chapter 1"),
            "description": self.prompts_data.get("description", ""),
            "generated_at": datetime.now().isoformat(),
            "upload_required": False,
            "episodes": episodes
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(series_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"\n✅ Saved series content to: {output_path}")
        return str(output_path)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Generate video content using GPT")
    parser.add_argument(
        "--prompts",
        type=str,
        default=str(PROJECT_ROOT / "config" / "accounts" / "cru" / "prompts.json"),
        help="Path to prompts.json file"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output path for series JSON (default: same directory as prompts)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip API calls and use placeholder content"
    )
    
    args = parser.parse_args()
    
    print("🎬 CRU GPT Content Generator")
    print("=" * 50)
    
    try:
        generator = GPTContentGenerator(
            prompts_path=args.prompts,
            dry_run=args.dry_run
        )
        
        episodes = generator.generate_all()
        output_path = generator.save_series_content(episodes, args.output)
        
        print("\n" + "=" * 50)
        print(f"✅ Generated {len(episodes)} video content entries")
        print(f"📁 Output: {output_path}")
        print("\nNext steps:")
        print("  1. Review/edit the generated content in chapter_1_series.json")
        print("  2. Run: python scripts/generate_series.py")
        
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

