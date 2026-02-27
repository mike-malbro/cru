#!/usr/bin/env bash
# Render all 6 videos in the Mindset Series.
# Run from anywhere; script cd's to Cru project root.

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"
echo "Rendering 6 videos (Mindset Series)..."
python scripts/generate_series.py
echo "Done. Check outputs/cru/Mindset_Series/ and outputs/cru/latest/"
