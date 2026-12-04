# SAAHI - Smart Study Buddy

**An embedded study assistant that monitors study-session context and provides timely feedback.**

SAAHI (صاحي, meaning "awake" or "alert") is a university embedded-systems project that combines a microcontroller-based desk device with a Python computer-vision host application. The concept monitors eye state, physical activity, and ambient light, then provides visual and audible feedback to help a student maintain a more consistent study routine.

> **Repository status:** This repository is a cleaned project snapshot containing the Python host prototype, its Flask dashboard, a webcam test utility, and the submitted project documents. The ESP32-S3 Arduino firmware (`study_buddy.ino` / board configuration files) was not included in the supplied ZIP. Therefore, the full hardware behavior described in the report cannot be rebuilt from this repository alone.

## What the project is designed to do

- Monitor eye state using a camera and MediaPipe Face Mesh.
- Calculate the Eye Aspect Ratio (EAR) from six landmarks around each eye.
- Detect prolonged eye closure or the absence of a face.
- Use a PIR sensor to detect a lack of movement.
- Use an LDR sensor to estimate whether the study area is too dark.
- Provide graduated feedback through LEDs and a buzzer.
- Support four study-session modes: `IDLE`, `STUDYING`, `SKIPPING`, and `ON_BREAK`.
- Show session telemetry and focus trends in a browser dashboard.
- Provide physical START, SKIP, and BREAK controls through the proposed ESP32-S3 device.

The hardware and operating details above are taken from the submitted project report and presentation. See [`docs/HARDWARE_REFERENCE.md`](docs/HARDWARE_REFERENCE.md).

## System architecture

The intended architecture has two cooperating layers:

1. **Embedded hardware layer** - ESP32-S3 WROOM with OV2640 camera, PIR motion sensor, LDR light sensor, three buttons, LEDs, buzzer, 16x2 LCD, and 0.96-inch OLED.
2. **Python host layer** - OpenCV and MediaPipe for camera processing and EAR-based eye-state classification, with Flask serving the dashboard and telemetry API.

### What is actually present in this repository

| Component | Included status |
|---|---|
| Flask application (`app.py`) | Included |
| HTML/CSS/JavaScript dashboard | Included |
| Local webcam capture via OpenCV | Included |
| MediaPipe Face Mesh + EAR processing | Included in the Python host code |
| Optional serial connection to ESP32 | Partial host-side support |
| ESP32-S3 firmware / Arduino `.ino` | **Not included** |
| `board_config.h` / camera pin configuration | **Not included** |
| Hardware wiring or PCB source files | **Not included** |
| Database / cloud backend / user accounts | Not part of this prototype |

The current Python code opens the computer's local camera (`SAHI_CAMERA_INDEX`, default `0`). It does **not** receive the OV2640 JPEG stream over serial as described in the report. There is also a protocol mismatch: the host code currently expects telemetry lines in the form `E:<ldr>,<pir>,<MM:SS>,<is_break>,<focus_score>`, sends a one-byte eye-state code, and sends settings as `S,<study_seconds>,<break_seconds>`. The report describes a different serial framing/token protocol and 921600 baud, while the original Python source used 115200 baud. The host defaults in this repository preserve the existing Python source behavior; do not assume that the ESP32 firmware will communicate until both sides are made consistent.

## Repository structure

```text
SAAHI-Smart-Study-Buddy/
├── app.py                         # Flask host, webcam processing, telemetry API
├── templates/
│   └── index.html                 # Browser dashboard
├── tools/
│   └── test_camera.py             # Local webcam diagnostic utility
├── docs/
│   ├── HARDWARE_REFERENCE.md      # Components and pin references from the report
│   ├── IMPLEMENTATION_STATUS.md   # Verified scope and known gaps
│   ├── project-report-redacted.pdf
│   └── project-presentation.pdf
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Run the Python dashboard

Recommended environment: **Python 3.10 or 3.11**.

### 1. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Start the dashboard

```powershell
python app.py
```

Open `http://127.0.0.1:8080` in your browser.

The application defaults to **simulation mode** when the ESP32 serial port is unavailable. The Python host attempts to open the local webcam at index `0`; camera access depends on Windows camera permissions and the camera being available.

### Optional configuration

The application reads these environment variables:

| Variable | Default | Purpose |
|---|---:|---|
| `SAHI_CAMERA_INDEX` | `0` | OpenCV camera index or source |
| `SAHI_SERIAL_PORT` | `COM3` | ESP32 serial port; set to `none` to disable |
| `SAHI_SERIAL_BAUD` | `115200` | Serial baud rate used by the current host code |
| `SAHI_HOST` | `127.0.0.1` | Flask bind address |
| `SAHI_PORT` | `8080` | Flask port |

Example PowerShell configuration:

```powershell
$env:SAHI_CAMERA_INDEX = "0"
$env:SAHI_SERIAL_PORT = "none"
$env:SAHI_HOST = "127.0.0.1"
$env:SAHI_PORT = "8080"
python app.py
```

To test camera access separately:

```powershell
python tools/test_camera.py
```

## Eye-state logic

The Python host uses MediaPipe Face Mesh landmarks to calculate the EAR:

\[
EAR = \frac{d(p_2,p_6) + d(p_3,p_5)}{2d(p_1,p_4)}
\]

The current host applies the following interpretation:

| State code | Interpretation |
|---:|---|
| `0` | Eyes closed for at least 2 seconds (`EAR < 0.25`) |
| `1` | Drowsy / transitional (`EAR < 0.30`) |
| `2` | Focused (`EAR >= 0.30`) |
| `3` | No face detected for at least 20 seconds |

These are heuristic thresholds, not a medical or clinical assessment. Results depend on camera angle, lighting, face visibility, and individual differences.

## Privacy and safety

- The dashboard exposes a live camera feed at `/video_feed`.
- Flask binds to `127.0.0.1` by default so the camera stream is not exposed to the local network by default.
- Do not change `SAHI_HOST` to `0.0.0.0` or expose this service publicly without adding authentication, access controls, and a secure deployment design.
- The application does not intentionally save camera frames or build a user profile.
- The dashboard's telemetry is a demonstration/prototype and should not be treated as a reliable measurement of academic performance, attention, fatigue, or health.

## Project documents

- [`docs/project-report-redacted.pdf`](docs/project-report-redacted.pdf) - submitted report with student ID numbers removed from the cover page.
- [`docs/project-presentation.pdf`](docs/project-presentation.pdf) - project presentation.
- [`docs/IMPLEMENTATION_STATUS.md`](docs/IMPLEMENTATION_STATUS.md) - scope, gaps, and integration notes.
- [`docs/HARDWARE_REFERENCE.md`](docs/HARDWARE_REFERENCE.md) - hardware list and pin references as documented by the team.

## Publishing note

The presentation PDF includes the project team's names. Keep this repository private unless the other team members agree to public publication. Student ID numbers have been removed from the report cover page.

## Credits

Academic project developed for the Embedded Systems course (1905330), Artificial Intelligence Department, University of Jordan, academic year 2025-2026.

