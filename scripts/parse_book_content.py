#!/usr/bin/env python3
"""
Parse "Becoming More Effective in Less Time" book content
and generate 3-tiered text sequences for CRU video series.

Extracts key content from the book and formats it as 3-tiered text
for use in the CRU animation pipeline.
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Any


def extract_chapter_content(book_path: str) -> List[Dict[str, Any]]:
    """
    Extract chapter content from the book and format as 3-tiered text sequences.
    
    Args:
        book_path: Path to the book text file
        
    Returns:
        List of episode dictionaries with tier_1, tier_2, tier_3 text
    """
    with open(book_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    episodes = []
    
    # Extract chapters
    chapter_pattern = r'Chapter (\d+)\s*\n\s*\n\s*([^\n]+)\s*\n\s*\n\s*([^\n]+)'
    chapters = re.finditer(chapter_pattern, content, re.MULTILINE)
    
    chapter_data = []
    for match in chapters:
        chapter_num = match.group(1)
        chapter_title = match.group(2).strip()
        chapter_subtitle = match.group(3).strip()
        chapter_start = match.start()
        chapter_data.append({
            'number': int(chapter_num),
            'title': chapter_title,
            'subtitle': chapter_subtitle,
            'start_pos': chapter_start
        })
    
    # Extract content for each chapter
    for i, chapter in enumerate(chapter_data):
        start_pos = chapter['start_pos']
        end_pos = chapter_data[i + 1]['start_pos'] if i + 1 < len(chapter_data) else len(content)
        chapter_text = content[start_pos:end_pos]
        
        # Extract key sentences for 3-tiered format
        tier_1, tier_2, tier_3 = _extract_three_tiers(chapter_text, chapter)
        
        if tier_1 and tier_2 and tier_3:
            episodes.append({
                'episode_number': chapter['number'],
                'chapter_title': chapter['title'],
                'chapter_subtitle': chapter['subtitle'],
                'tier_1': tier_1,
                'tier_2': tier_2,
                'tier_3': tier_3
            })
    
    return episodes


def _extract_three_tiers(chapter_text: str, chapter: Dict[str, Any]) -> tuple:
    """
    Extract 3-tiered text from chapter content.
    
    Strategy:
    - Tier 1: Chapter title or key concept statement
    - Tier 2: Supporting definition or explanation (first meaningful sentence)
    - Tier 3: Key takeaway or impactful statement
    """
    # Clean up text
    lines = [line.strip() for line in chapter_text.split('\n') if line.strip()]
    
    # Remove page numbers, form feed characters, and empty lines
    lines = [line for line in lines if not re.match(r'^\d+$', line) and line != '' and len(line) > 5]
    
    # Tier 1: Chapter title
    tier_1 = chapter['title']
    
    # Tier 2: Look for first substantial sentence that defines or explains the concept
    tier_2 = None
    # Skip chapter title and subtitle lines
    start_idx = 0
    for i, line in enumerate(lines):
        if chapter['title'] in line or chapter['subtitle'] in line:
            start_idx = i + 1
            break
    
    # Look for definition/explanation sentences (usually contain "is", "are", "means", "about")
    for line in lines[start_idx:start_idx + 30]:
        if len(line) > 40 and len(line) < 180:
            # Check if it's a definition or explanation
            lower_line = line.lower()
            if any(word in lower_line for word in ['is', 'are', 'means', 'about', 'refers', 'involves', 'will influence']):
                # Make sure it's a complete sentence
                if line.endswith('.') or len(line) > 60:
                    tier_2 = line
                    break
    
    # If no definition found, use first substantial sentence
    if not tier_2:
        for line in lines[start_idx:start_idx + 25]:
            if len(line) > 50 and len(line) < 200 and line.endswith('.'):
                tier_2 = line
                break
    
    # Tier 3: Look for impactful statements, key takeaways, or action-oriented content
    tier_3 = None
    
    # First, check for "Time for Action" or "Time for Reflection" sections
    for i, line in enumerate(lines):
        if 'Time for Action' in line or 'Time for Reflection' in line:
            # Get first bullet point or meaningful statement after the header
            for j in range(i + 1, min(i + 10, len(lines))):
                candidate = lines[j]
                if candidate and len(candidate) > 25:
                    # Remove bullet points if present
                    candidate = re.sub(r'^[•\-\*]\s*', '', candidate)
                    if len(candidate) > 25 and len(candidate) < 150:
                        tier_3 = candidate
                        break
            if tier_3:
                break
    
    # If no action section found, look for impactful statements in the chapter
    if not tier_3:
        # Look for sentences with strong language (can, will, must, should, important, powerful, transform)
        for line in lines[start_idx + 5:start_idx + 50]:
            if len(line) > 50 and len(line) < 200:
                lower_line = line.lower()
                if any(word in lower_line for word in ['can', 'will', 'must', 'should', 'important', 'key', 'essential', 'powerful', 'transform', 'change', 'grow', 'develop', 'help', 'allow']):
                    if line.endswith('.') or len(line) > 70:
                        # Avoid repeating tier_2
                        if line != tier_2 and chapter['subtitle'] not in line:
                            tier_3 = line
                            break
    
    # Final fallback: use meaningful sentences
    if not tier_2:
        tier_2 = chapter['subtitle']
    if not tier_3:
        # Use a meaningful sentence from middle/later in the chapter
        for line in lines[start_idx + 15:start_idx + 60]:
            if len(line) > 50 and len(line) < 200 and line.endswith('.'):
                # Avoid repeating tier_2
                if line != tier_2 and chapter['subtitle'] not in line:
                    tier_3 = line
                    break
    
    # Ultimate fallback
    if not tier_3:
        if chapter['subtitle'] != tier_2:
            tier_3 = chapter['subtitle']
        else:
            tier_3 = "This concept can transform your life."
    
    # Clean and truncate
    tier_1 = tier_1[:80] if len(tier_1) > 80 else tier_1
    tier_2 = tier_2[:120] if len(tier_2) > 120 else tier_2
    tier_3 = tier_3[:120] if len(tier_3) > 120 else tier_3
    
    # Remove extra whitespace
    tier_1 = ' '.join(tier_1.split())
    tier_2 = ' '.join(tier_2.split())
    tier_3 = ' '.join(tier_3.split())
    
    return tier_1, tier_2, tier_3


def generate_book_series_config(episodes: List[Dict[str, Any]], output_path: str) -> None:
    """
    Generate book_series_content.json configuration file.
    
    Args:
        episodes: List of episode dictionaries
        output_path: Path to save the JSON file
    """
    series_data = {
        "series_name": "Becoming More Effective in Less Time - TEST SERIES",
        "series_type": "test",
        "upload_required": False,
        "episodes": []
    }
    
    for episode in episodes:
        episode_config = {
            "episode_number": episode['episode_number'],
            "chapter": f"Chapter {episode['episode_number']}: {episode['chapter_title']}",
            "tier_1": episode['tier_1'],
            "tier_2": episode['tier_2'],
            "tier_3": episode['tier_3'],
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
                "title": f"TEST SERIES - {episode['chapter_title']}",
                "description": f"TEST SERIES - {episode['chapter_subtitle']}\n\n{episode['tier_1']}\n{episode['tier_2']}\n{episode['tier_3']}",
                "keywords": f"test series, {episode['chapter_title'].lower()}, personal development, mindset"
            }
        }
        series_data["episodes"].append(episode_config)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(series_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Generated book series config with {len(episodes)} episodes: {output_path}")


def main():
    """Main function to parse book and generate series config."""
    book_path = "/Users/michaelmaloney/Downloads/Becoming More Effective in Less Time.txt"
    output_path = "/Users/michaelmaloney/Desktop/aemon/config/accounts/cru/book_series_content.json"
    
    # Create output directory if it doesn't exist
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    print("📚 Parsing book content...")
    episodes = extract_chapter_content(book_path)
    
    # Limit to first 10 episodes for TEST SERIES
    episodes = episodes[:10]
    
    print(f"📝 Extracted {len(episodes)} episodes")
    for ep in episodes:
        print(f"   Episode {ep['episode_number']}: {ep['chapter_title']}")
    
    print("\n🎬 Generating book series configuration...")
    generate_book_series_config(episodes, output_path)
    
    print(f"\n✅ Book series config generated: {output_path}")
    print(f"   Ready to generate {len(episodes)} test videos")


if __name__ == "__main__":
    main()

