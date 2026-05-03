# IRON Training Tracker

A single-file progressive web app for tracking strength training, nutrition, bodyweight, and stretching. No backend, no database — everything lives in your browser's localStorage and one JSON file that you own.

---

## What this is

- **iron-tracker.html / index.html** — the app itself (identical files). Open locally or host on GitHub Pages.
- **iron-data.json** — your personal data file. Never committed to git. Syncs via iCloud + the watcher script.
- **iron_watcher.py** — Mac background script that auto-merges iPhone exports into `iron-data.json` within 30 seconds.

---

## Mac Setup

**First-time setup:**

```bash
cd "/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness"
bash scripts/setup.sh
```

This will verify your environment, create `iron-data.json` if missing, and add the `iron-watch` alias to your shell.

**Open the app:**

Open `index.html` in Chrome or Safari. Click **Open** in the file bar and select `iron-data.json`. The app remembers the file handle — subsequent visits auto-resume without clicking Open.

**Start the watcher:**

```bash
iron-watch
```

Leave it running in a terminal tab. It checks `~/Downloads` every 30 seconds for `iron-data-*.json` exports from your iPhone.

---

## iPhone Setup

1. Go to `https://USERNAME.github.io/iron-tracker` in Safari.
2. Tap Share → **Add to Home Screen** (makes it a standalone app icon).
3. Open the app, tap **Open** and select your `iron-data.json` from iCloud Drive → Fitness.

> Safari on iPhone does not support the File System Access API, so the app uses a standard file picker for loading and **Export** for saving back.

---

## Daily Workflow

### Mac

1. Open `index.html` (or the GitHub Pages URL).
2. The app auto-resumes your `iron-data.json` — no action needed if you used it recently.
3. Log your session in the **Tracker** tab.
4. **Cmd+S** saves directly back to `iron-data.json`.
5. The watcher (if running) auto-merges any phone exports in the background.

### iPhone

1. Open the IRON app from your Home Screen.
2. Tap **Open** → select `iron-data.json` from iCloud Drive → Fitness.
3. Log sessions, meals, bodyweight as normal.
4. When done, tap **Export** in the file bar. This downloads `iron-data-YYYY-MM-DD.json` to your Files.
5. Move the exported file to `~/Downloads` on your Mac, or let iCloud put it there — the watcher picks it up automatically.

---

## How Sync Works

```
iPhone Safari
  → log session
  → tap Export
  → iron-data-2026-05-03.json saved to Files / Downloads

Mac watcher (iron-watch)
  → checks ~/Downloads every 30s
  → finds iron-data-2026-05-03.json
  → backs up iron-data.json → iron-data.backup.json
  → merges new sessions/meals/bodyweight into iron-data.json
  → fires macOS notification: "Merged N new item(s)"
  → moves export to ~/Downloads/iron-exports-processed/

iCloud
  → syncs updated iron-data.json to all devices automatically
```

Merge rules:
- **Sessions** — appended by ID, never overwritten.
- **Bodyweight** — merged by date, incoming wins on conflict.
- **Nutrition** — merged at meal level by meal ID.
- **Workouts** — new templates added; existing templates kept on conflict.
- **Stretching** — appended by session ID, never overwritten.

---

## How to Update and Push the App to GitHub Pages

After editing `iron-tracker.html`, keep `index.html` in sync:

```bash
cp iron-tracker.html index.html
```

Then commit and push:

```bash
cd "/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness"

git add index.html iron-tracker.html iron_watcher.py scripts/setup.sh README.md .gitignore
git commit -m "Update IRON tracker"
git push
```

GitHub Pages serves `index.html` from the `main` branch root automatically.

---

## Troubleshooting

### No data on open

- Click **Open** in the file bar and select `iron-data.json` from `iCloud Drive → Fitness`.
- If the file doesn't exist yet, run `bash scripts/setup.sh` on your Mac to create it.

### Save failed

- On Mac (Chrome): make sure you opened the file via the **Open** button first — the app needs a file handle to save directly.
- On iPhone (Safari): use **Export** instead. Safari cannot write files directly; the watcher handles merging the export back.
- If `Cmd+S` fails, try **Export** as a backup and move the file to `~/Downloads`.

### Watcher not picking up exports

1. Confirm the watcher is running: `iron-watch` in a terminal.
2. Confirm the exported file name starts with `iron-data-` and ends with `.json`.
3. Check the exported file landed in `~/Downloads`, not Files/iCloud (move it manually if needed).
4. Check `iron-watcher.log` in the Fitness folder for error messages.
5. If `~/Downloads` doesn't exist, update `WATCH_FOLDER` at the top of `iron_watcher.py`.

### Data recovery from backup

The watcher backs up `iron-data.json` to `iron-data.backup.json` before every merge. To restore:

```bash
cd "/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness"
cp iron-data.backup.json iron-data.json
```

Then reopen the file in the app.

---

## GitHub Pages Deployment

**First time:**

```bash
cd "/Users/georgestuttard/Library/Mobile Documents/com~apple~CloudDocs/Fitness"

git init
git branch -M main

git add index.html iron-tracker.html iron_watcher.py scripts/setup.sh README.md .gitignore
git status

git commit -m "Initial IRON tracker deployment"

git remote add origin https://github.com/USERNAME/iron-tracker.git
git push -u origin main
```

Then in GitHub:
**Settings → Pages → Deploy from branch → main → / (root)**

Your app will be live at:
**https://USERNAME.github.io/iron-tracker**

> Replace `USERNAME` with your GitHub username.
