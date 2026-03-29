# ASCII Camera 🎨

Real-time webcam feed rendered as ASCII art.
Colors, resolution, and character density are all adjustable on the fly.

---

## Features

- Live ASCII rendering from webcam
- Adjustable color palette — from 1 color to unlimited
- **Variety slider:** pull colors toward dominant tones or toward rare/outlier colors
- Font size control with mouse wheel
- Resolution control with `+` / `-` keys
- Threaded processing — UI stays responsive even at high resolution

---

## How to Run

```bash
pip install opencv-python pillow numpy
python cameratoascii.py
```

### Controls

| Input | Action |
|---|---|
| Mouse wheel | Font size |
| `+` / `-` | Resolution up / down |
| Color count field | Number of colors in palette |
| Variety slider | Left = dominant colors, Right = rare/outlier colors |
| Unlimited checkbox | Skip quantization, use full color |

---

## How the Color System Works

Standard k-means finds the most *common* colors, which often misses vivid but rare ones.
This tool splits the budget: part of the palette goes to dominant colors (k-means),
the rest goes to the most visually distant colors (max-min selection).
The variety slider controls how that budget is split.
