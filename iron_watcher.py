#!/usr/bin/env python3
"""
IRON Training Tracker — Auto-Merge Watcher
==========================================
Run this on your Mac and leave it in the background.
It watches a folder for exported phone JSON files and
automatically merges them into your main iron-data.json.

Usage:
    python3 iron_watcher.py

Config:
"""

# ──────────────────────────────────────────
MAIN_FILE    = "/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness/iron-data.json"
WATCH_FOLDER = "~/Downloads"
EXPORT_PREFIX = "iron-data-"
CHECK_INTERVAL_SECONDS = 30
# ──────────────────────────────────────────

import json, os, time, shutil, glob, subprocess, sys
from pathlib import Path
from datetime import datetime

MAIN_FILE    = Path(MAIN_FILE).expanduser()
WATCH_FOLDER = Path(WATCH_FOLDER).expanduser()
BACKUP_FILE  = MAIN_FILE.parent / "iron-data.backup.json"
LOG_FILE     = MAIN_FILE.parent / "iron-watcher.log"
LOG_MAX_BYTES = 1_000_000  # 1 MB


# ── Logging ──────────────────────────────────────────────────
def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    _write_log(line)

def _write_log(line):
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > LOG_MAX_BYTES:
            rotated = LOG_FILE.with_suffix(".1.log")
            shutil.move(str(LOG_FILE), str(rotated))
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass  # never crash on log failure


# ── JSON helpers ─────────────────────────────────────────────
def load_json_safe(path, retries=3, delay=1.0):
    for attempt in range(retries):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            if attempt < retries - 1:
                log(f"  JSON parse error on {path.name}, retrying in {delay}s…")
                time.sleep(delay)
            else:
                raise
        except Exception:
            raise
    return None

def save_json(path, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    shutil.move(str(tmp), str(path))

def backup_main():
    if MAIN_FILE.exists():
        shutil.copy2(str(MAIN_FILE), str(BACKUP_FILE))


# ── macOS notification ────────────────────────────────────────
def notify(title, message):
    try:
        script = f'display notification "{message}" with title "{title}"'
        subprocess.run(["osascript", "-e", script], check=False, capture_output=True)
    except Exception:
        pass


# ── Startup validation ────────────────────────────────────────
def validate_config():
    ok = True
    if not WATCH_FOLDER.exists():
        log(f"✗ Watch folder not found: {WATCH_FOLDER}")
        ok = False
    MAIN_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not MAIN_FILE.exists():
        _create_empty_main()
    return ok

def _create_empty_main():
    empty = {
        "meta": {
            "version": "1", "app": "IRON Training Tracker",
            "created": datetime.now().isoformat(),
            "last_saved": datetime.now().isoformat()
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
    save_json(MAIN_FILE, empty)
    log(f"Created new main file: {MAIN_FILE}")


# ── Merge logic ───────────────────────────────────────────────
def merge(main, incoming):
    """Merge incoming export into main data. Returns count of new items."""
    changes = 0

    # SESSIONS — append by ID, never overwrite
    existing_ids = {s["id"] for s in main.get("sessions", [])}
    new_sessions = [s for s in incoming.get("sessions", []) if s["id"] not in existing_ids]
    if new_sessions:
        main["sessions"] = sorted(
            main.get("sessions", []) + new_sessions,
            key=lambda s: s["date"], reverse=True
        )
        changes += len(new_sessions)
        log(f"  + {len(new_sessions)} new session(s)")

    # BODYWEIGHT — merge by date, incoming wins
    bw_map = {e["date"]: e for e in main.get("bodyweight", [])}
    for e in incoming.get("bodyweight", []):
        key = e.get("date")
        if key not in bw_map:
            changes += 1
            log(f"  + bodyweight entry {key}")
        bw_map[key] = e
    main["bodyweight"] = sorted(bw_map.values(), key=lambda x: x["date"])

    # NUTRITION — merge at meal level by meal ID
    nut_map = {d["date"]: d for d in main.get("nutrition", [])}
    for in_day in incoming.get("nutrition", []):
        date = in_day["date"]
        if date not in nut_map:
            nut_map[date] = in_day
            changes += 1
            log(f"  + nutrition day {date}")
        else:
            existing_meal_ids = {m["id"] for m in nut_map[date].get("meals", [])}
            new_meals = [m for m in in_day.get("meals", []) if m["id"] not in existing_meal_ids]
            if new_meals:
                nut_map[date]["meals"] = sorted(
                    nut_map[date]["meals"] + new_meals,
                    key=lambda m: m.get("time", "")
                )
                changes += len(new_meals)
                log(f"  + {len(new_meals)} new meal(s) on {date}")
    main["nutrition"] = sorted(nut_map.values(), key=lambda d: d["date"], reverse=True)

    # WORKOUTS — add new, keep existing on conflict
    existing_wkts = main.get("workouts", {})
    for name, wkt in incoming.get("workouts", {}).items():
        if name not in existing_wkts:
            existing_wkts[name] = wkt
            changes += 1
            log(f"  + new workout template: {name}")
    main["workouts"] = existing_wkts

    # STRETCHING — append sessions/log by ID
    str_data = main.get("stretching", {})
    if isinstance(str_data, dict):
        str_log = str_data.get("log", str_data.get("sessions", []))
    else:
        str_log = []
    existing_str_ids = {s["id"] for s in str_log}
    in_str = incoming.get("stretching", {})
    in_str_log = in_str.get("log", in_str.get("sessions", [])) if isinstance(in_str, dict) else []
    new_stretches = [s for s in in_str_log if s["id"] not in existing_str_ids]
    if new_stretches:
        str_log = sorted(str_log + new_stretches, key=lambda s: s["date"], reverse=True)
        if isinstance(str_data, dict):
            str_data["log"] = str_log
        main["stretching"] = str_data
        changes += len(new_stretches)
        log(f"  + {len(new_stretches)} new stretch session(s)")

    # Update meta
    main["meta"] = main.get("meta", {})
    main["meta"]["last_saved"] = datetime.utcnow().isoformat() + "Z"
    main["meta"]["last_merged"] = datetime.now().isoformat()

    return changes


# ── Export processing ─────────────────────────────────────────
def find_exports():
    pattern = str(WATCH_FOLDER / f"{EXPORT_PREFIX}*.json")
    return sorted(glob.glob(pattern))

def process_export(export_path):
    export_path = Path(export_path)
    log(f"Found export: {export_path.name}")
    try:
        incoming = load_json_safe(export_path)
        main     = load_json_safe(MAIN_FILE)
        changes  = merge(main, incoming)
        if changes > 0:
            backup_main()
            save_json(MAIN_FILE, main)
            msg = f"Merged {changes} new item(s)"
            log(f"✓ {msg} into {MAIN_FILE.name}")
            notify("IRON Tracker", f"{msg} from {export_path.name}")
        else:
            log(f"✓ No new data in {export_path.name} — already up to date")
        archive_dir = WATCH_FOLDER / "iron-exports-processed"
        archive_dir.mkdir(exist_ok=True)
        shutil.move(str(export_path), str(archive_dir / export_path.name))
        log(f"  Archived to {archive_dir.name}/")
    except json.JSONDecodeError:
        log(f"✗ Could not parse {export_path.name} — skipping")
    except Exception as e:
        log(f"✗ Error processing {export_path.name}: {e}")


# ── Main ──────────────────────────────────────────────────────
def main():
    print("=" * 52)
    print("  IRON Training Tracker — Auto-Merge Watcher")
    print("=" * 52)
    print(f"  Main file:    {MAIN_FILE}")
    print(f"  Watch folder: {WATCH_FOLDER}")
    print(f"  Check every:  {CHECK_INTERVAL_SECONDS}s")
    print(f"  Export prefix: {EXPORT_PREFIX}*.json")
    print("=" * 52)
    print("  Running... press Ctrl+C to stop")
    print()

    if not validate_config():
        sys.exit(1)

    for export in find_exports():
        process_export(export)

    while True:
        time.sleep(CHECK_INTERVAL_SECONDS)
        exports = find_exports()
        for export in exports:
            process_export(export)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nWatcher stopped.")
