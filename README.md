# Neon Fruit Ninja

A webcam-controlled arcade game built with **Python**, **Pygame**, **OpenCV**, and **MediaPipe**. Move your index finger through the fruit to slice it. The interface blends a dark cyberpunk HUD with pastel pink and electric cyan accents.

## Features

- Real-time mirrored webcam preview with hand landmarks and gesture status.
- Index-finger blade with smoothed tracking and a neon motion trail.
- Fruit slicing, score/combo tracking, floating score popups, and particle bursts.
- Harmless bombs and no life limit: play continuously and chase a high score.
- Player name entry screen, animated HUD, and pause control.
- Camera inference runs in a background thread so tracking does not block the Pygame loop.

## Demo

### Gameplay video

[Watch the gameplay recording](<demo/Screen%20Recording%202026-11-29%20104818.mp4>)

### Screenshots

#### Welcome screen

![Neon Fruit Ninja gameplay](<demo/Screenshot%202026-11-29%20104700.png>)

#### Game view

![Neon Fruit Ninja game view](<demo/Screenshot%202026-11-29%20104833.png>)

## Requirements

- Python 3.10 or 3.11 (64-bit recommended for MediaPipe compatibility)
- A webcam
- Windows, macOS, or Linux

## Setup

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, run this in the same terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## How to play

1. Allow the app to use your webcam.
2. Enter a player name and press **Enter**.
3. Keep your hand visible in the camera preview. Move your **index fingertip** through fruit to slice it.
4. Slicing fruit adds score; consecutive fruit slices build your combo. Bombs are harmless.
5. Press **P** to pause or **Esc** to quit.

The camera panel stays visible in the upper-right corner. It shows the mirrored camera feed, detected hand skeleton, fingertip marker, and current tracking status.

## Controls and tuning

| Input     | Action                                |
| --------- | ------------------------------------- |
| Type name | Enter player name on the start screen |
| Enter     | Start the game                        |
| P         | Pause or resume                       |
| Esc       | Quit                                  |

The default webcam index is `0` in `main.py`. If the wrong camera opens, change `CAMERA_INDEX` to `1` or another available device index.

## Hand tracking notes

The project uses MediaPipe's pretrained hand-landmark model. It does not train a custom model. The index fingertip landmark (number 8) controls the blade; the other landmarks are drawn in the preview. For better detection, face your palm toward the camera, keep your hand fully in frame, move closer, and use bright even lighting. The camera panel reports whether the camera is unavailable or no hand is currently detected.

## Architecture

```mermaid
flowchart LR
    Main[main.py<br/>Pygame loop and screens] --> Tracker[camera_tracker.py<br/>camera and MediaPipe]
    Main --> Entities[entities.py<br/>fruit, particles, geometry]
    Tracker -->|fingertip + gesture + preview| Main
    Main -->|slice events| Entities
    Entities -->|score effects and entities| Main
```

The camera worker captures frames and runs hand inference in the background. The main thread reads the latest tracking result, updates the game, and draws the UI at the Pygame frame rate.

```mermaid
sequenceDiagram
    participant Cam as Webcam
    participant Worker as Camera worker
    participant MP as MediaPipe Hands
    participant Game as Pygame game loop
    Cam->>Worker: video frame
    Worker->>MP: mirrored RGB frame
    MP-->>Worker: hand landmarks
    Worker-->>Game: latest fingertip and preview snapshot
    Game->>Game: test fingertip path against fruit
    Game-->>Game: update score, combo, particles, HUD
```

## Project layout

```text
neon-fruit-ninja/
├── main.py              # Pygame screens, input, game loop, and HUD
├── camera_tracker.py    # Webcam capture and MediaPipe hand tracking
├── entities.py          # Fruit, particles, spawning, and geometry
├── requirements.txt     # Runtime dependencies
├── README.md            # Setup, play guide, and architecture
└── .gitignore           # Python and local development exclusions
```

## Troubleshooting

- **Camera unavailable:** close other apps using the webcam, check OS camera permissions, and try another `CAMERA_INDEX`.
- **No hand detected:** improve lighting, face your palm toward the camera, keep the full hand in view, and move a little closer.
- **Tracking feels delayed:** close other camera-heavy apps and reduce webcam resolution in `CameraTracker` if needed.
- **MediaPipe installation fails:** use 64-bit Python 3.10 or 3.11 and recreate the virtual environment.
- **Hand appears in preview but blade is hard to see:** move your index fingertip clearly through the play area; the blade follows fingertip position, not the whole hand.

## Dependencies

Pinned dependencies are listed in [`requirements.txt`](requirements.txt). Install them with `pip install -r requirements.txt`.
