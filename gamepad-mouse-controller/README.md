# Gamepad Mouse Controller 🎮

Control your mouse entirely with a gamepad. No keyboard, no mouse needed.
Built because I wanted to see if a controller could replace desktop input entirely.

---

## What it does

**Mouse mode** (default):
- Left analog stick → move cursor
- X → left click (hold to drag)
- B → right click
- Right analog → scroll
- R2 → speed boost, R2+L2 → super speed

**Keyboard mode** (toggle with L1):
- Type using button combinations — letters are mapped by frequency (e, t, a... first)
- L2 → confirm and send character
- R1 → backspace (hold longer for faster delete)
- R2 → enter
- Up arrow → switch between letter and symbol mode

---

## How to Run

```bash
pip install pygame pynput pyautogui
python gamepad_mouse.py
```

Connect your gamepad before running. Tested with a standard Xbox-style controller.

---

## Notes

Button IDs are mapped for Xbox-style controllers.
If your gamepad has different mappings, uncomment the debug section at the top of the loop
to print button IDs and remap accordingly.
