# Cru Video Series

Video series pipeline for Cru's book content (e.g. Mindset Series from "Becoming More Effective in Less Time").

## Render full series (6 videos)

To render all 6 episodes in one run (~20–25 min total):

```bash
./scripts/render_6_videos.sh
```

Or from the project root:

```bash
python scripts/generate_series.py
```

- Uses `config/accounts/cru/chapter_1_series.json` (6 episodes).
- Outputs: `outputs/cru/latest/` and `outputs/cru/Mindset_Series/` (one file per episode).

## Other commands

| Goal | Command |
|------|---------|
| Render one episode | `python scripts/generate_series.py --episode 1` (or 2–6) |
| List episodes | `python scripts/generate_series.py --list` |
| Use a different series file | `python scripts/generate_series.py --series path/to/series.json` |

## Content and config

- **Series content:** `config/accounts/cru/chapter_1_series.json`
- **Prompt templates:** `config/accounts/cru/prompts.json`
- **Generate content from prompts (GPT):** `python scripts/gpt_content_generator.py` (optional; requires `OPENAI_API_KEY` in `.env`)
