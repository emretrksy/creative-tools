# Hand Mouse Controller 🖐️

Control your mouse with hand gestures using your webcam.
Uses MediaPipe's Hand Landmarker to track finger positions in real time.

---

## Gestures

| Gesture | Action |
|---|---|
| Index finger tip position | Move cursor |
| Close hand (3+ fingers down) | Left click |
| Thumb + pinky close together | Double click |
| Thumb + middle finger close together | Click and drag |

---

## How to Run

```bash
pip install -r requirements.txt
python hand_mouse_controller.py
```

The model file (`hand_landmarker.task`) downloads automatically on first run.
If it fails, the script will print the direct download URL.

**Note:** Screen resolution is hardcoded to 1920x1080.
Change `screen_width` and `screen_height` at the top of the file to match your display.

Press `q` to quit.

---

## Requirements

- Python 3.10+
- Webcam
- Good lighting (helps detection accuracy significantly)
