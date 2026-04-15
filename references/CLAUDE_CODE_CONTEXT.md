# Infection Simulation — Claude Code Context

## 🎯 Goal
Build an automated infection simulation that renders and exports TikTok-ready videos (9:16 vertical, 60 seconds).

---

## 🧠 Concept
A body of ~180 cells bouncing around a dark canvas:
- 🔵 **Healthy cells** — move randomly
- 🔴 **Infected cells** — spread to nearby cells on contact, can die over time
- 🟢 **Immune cells** — actively hunt and kill infected cells
- Ends when either **all infected are dead** (immune wins) or **all healthy are gone** (virus wins)

The video poses a question at the start:
> "Can 8 immune cells stop Ebola?"

And resolves it in 60 seconds — either "CONTAINED ✓" or "PANDEMIC ✗"

---

## 🖥️ Tech Stack
- **Python + Pygame** — simulation + rendering
- **ffmpeg** — stitch frames into MP4
- **JSON config files** — one per video variant
- **Pillow / numpy** — frame manipulation if needed

---

## 📁 App Structure
```
infection-sim/
├── main.py              # entry point, runs batch or single
├── simulation.py        # cell logic, physics, spread, immune AI
├── renderer.py          # pygame drawing, HUD, title cards
├── exporter.py          # saves frames → calls ffmpeg → outputs MP4
├── configs/
│   ├── covid.json
│   ├── ebola.json
│   ├── plague.json
│   └── flu.json
└── output/              # final MP4 files go here
```

---

## ⚙️ Config File Format
```json
{
  "disease": "Ebola",
  "cell_count": 180,
  "spread_rate": 0.008,
  "kill_rate": 0.015,
  "immune_count": 4,
  "immune_speed": 1.8,
  "duration_seconds": 60,
  "fps": 60,
  "resolution": [1080, 1920]
}
```

---

## 🎨 Visual Style
- **Background:** `#050A0F` near-black
- **Healthy cells:** cyan `#64DCFF` with soft radial glow
- **Infected cells:** red `#FF4020` with pulsing spikes radiating outward
- **Immune cells:** green `#2EFF7A` with orbiting shield ring
- **Dead cells:** dark grey faded circles with X mark
- **HUD top bar:** live counters — HEALTHY / INFECTED / DEAD / IMMUNE + elapsed time
- **Disease name** displayed at bottom center in red
- **Infection progress bar** along the bottom edge (fills red as infection spreads)
- **Intro card:** first 3 seconds show "Can X immune cells stop [DISEASE]?" white text on black
- **Outro card:** last 2 seconds show either "CONTAINED ✓" (green) or "PANDEMIC ✗" (red)

---

## 🧬 Simulation Logic

### Cell behaviour
- All cells start with random position and slow random velocity
- Cells bounce off the arena walls
- Small random direction nudges each frame to feel organic
- Cells have a `status`: healthy / infected / dead

### Infection spread
- Each frame, infected cells check nearby cells within `spread_radius = cell_radius * 3.5`
- If distance < spread_radius: `random() < spread_rate` → healthy becomes infected
- Each frame, infected cell has `random() < kill_rate` chance to die

### Immune cell AI
- Each immune cell scans all cells and locks onto the nearest infected one
- Moves toward target at `immune_speed` px/frame
- On contact (distance < immune_radius + cell_radius): infected cell dies instantly
- If no infected targets: wanders randomly

### Win/lose condition
- **Immune wins:** infected count reaches 0 (some dead cells allowed)
- **Virus wins:** healthy count reaches 0

---

## 🎬 Exporter Logic
```python
# Pseudo-code flow
frames = []
for tick in range(duration * fps):
    simulation.update()
    surface = renderer.draw(simulation.state)
    frames.append(surface_to_numpy(surface))

save_frames_to_disk(frames, "/tmp/frames/")
os.system("ffmpeg -r 60 -i /tmp/frames/frame_%05d.png -vcodec libx264 -pix_fmt yuv420p output/video.mp4")
```

---

## 🔁 CLI Usage
```bash
# Render single config
python main.py --config ebola

# Render all configs in /configs folder
python main.py --batch

# Render with custom output name
python main.py --config covid --out my_video.mp4
```

Each run saves MP4 to `/output/{disease}_{timestamp}.mp4`

---

## ✅ System Dependencies (already confirmed)
- Python 3.12 ✓
- pygame ✓
- ffmpeg 6.1.1 ✓
- Pillow ✓
- numpy ✓

---

## 📋 Instruction for Claude Code
> Build this full app exactly as described above. Start with `simulation.py` (pure logic, no rendering), then `renderer.py`, then `exporter.py`, then wire it all together in `main.py`. Create all 4 config JSON files. Make sure batch mode works — running `python main.py --batch` should render one MP4 per config file and save them all to `/output`.
