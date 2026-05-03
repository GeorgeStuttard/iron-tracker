#!/usr/bin/env bash
# IRON Training Tracker — Setup Script

FITNESS_DIR="/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness"
DATA_FILE="$FITNESS_DIR/iron-data.json"
ZSHRC="$HOME/.zshrc"
ALIAS_LINE="alias iron-watch='python3 \"/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness/iron_watcher.py\"'"

echo ""
echo "========================================"
echo "  IRON Training Tracker — Setup"
echo "========================================"
echo ""

# ── Check python3 ────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
  echo "✗ python3 not found. Install it from https://python.org or via Homebrew:"
  echo "  brew install python3"
  exit 1
fi
echo "✓ python3 found: $(python3 --version)"

# ── Verify Fitness folder ────────────────────────────────────
if [ ! -d "$FITNESS_DIR" ]; then
  echo "✗ Fitness folder not found: $FITNESS_DIR"
  exit 1
fi
echo "✓ Fitness folder exists"

# ── Verify required files ────────────────────────────────────
if [ ! -f "$FITNESS_DIR/iron-tracker.html" ]; then
  echo "✗ iron-tracker.html not found in Fitness folder"
  exit 1
fi
echo "✓ iron-tracker.html found"

if [ ! -f "$FITNESS_DIR/iron_watcher.py" ]; then
  echo "✗ iron_watcher.py not found in Fitness folder"
  exit 1
fi
echo "✓ iron_watcher.py found"

# ── Create iron-data.json if missing ────────────────────────
if [ ! -f "$DATA_FILE" ]; then
  echo ""
  echo "  Creating empty iron-data.json…"
  python3 - <<'PYEOF'
import json, os
from datetime import datetime
from pathlib import Path

p = Path("/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness/iron-data.json")
empty = {
    "meta": {
        "version": "1", "app": "IRON Training Tracker",
        "created": datetime.now().isoformat(),
        "last_saved": datetime.now().isoformat(),
        "athlete": ""
    },
    "settings": {
        "goal": "powerbuilding", "default_rest_seconds": 120,
        "nutrition_targets": {"calories": 2800, "protein": 200, "carbs": 300, "fat": 80}
    },
    "workouts": {}, "exercises": {}, "sessions": [],
    "bodyweight": [], "nutrition": [],
    "stretching": {"routines": {}, "log": []},
    "schedule": {"active_scenario": "sc1", "scenarios": []}
}
with open(p, "w") as f:
    json.dump(empty, f, indent=2)
print("  ✓ Created iron-data.json")
PYEOF
else
  echo "✓ iron-data.json already exists"
fi

# ── Add alias to ~/.zshrc ────────────────────────────────────
echo ""
if grep -qF "iron-watch" "$ZSHRC" 2>/dev/null; then
  echo "✓ iron-watch alias already in $ZSHRC"
else
  echo "" >> "$ZSHRC"
  echo "# IRON Training Tracker watcher" >> "$ZSHRC"
  echo "$ALIAS_LINE" >> "$ZSHRC"
  echo "✓ Added iron-watch alias to $ZSHRC"
  echo "  Run: source ~/.zshrc  (or open a new terminal)"
fi

# ── Summary ──────────────────────────────────────────────────
echo ""
echo "========================================"
echo "  Setup complete!"
echo "========================================"
echo ""
echo "  Next steps:"
echo "  1. Open index.html in Safari (iPhone) or Chrome/Safari (Mac)"
echo "  2. On Mac: run  iron-watch  to start the auto-merge watcher"
echo "  3. On iPhone: log sessions → Export → watcher picks up within 30s"
echo "  4. Push to GitHub Pages:  git push -u origin main"
echo ""

# ── Offer to start watcher ───────────────────────────────────
read -p "Start the watcher now? [y/N] " yn
case "$yn" in
  [Yy]*)
    echo ""
    echo "  Starting watcher… (Ctrl+C to stop)"
    echo ""
    python3 "$FITNESS_DIR/iron_watcher.py"
    ;;
  *)
    echo "  Run later with: iron-watch"
    echo ""
    ;;
esac
