# Implementation Status and Known Gaps

## Verified contents of the supplied archive

The archive contained only:

- `app.py` - Python Flask host application.
- `templates/index.html` - browser dashboard.
- `test_cam.py` - local webcam test.
- `Saahi report.pdf` - 18-page project report.
- `saahi_presentation.pdf` - 12-slide project presentation.
- A VS Code settings file and Python bytecode cache (excluded from the cleaned repository).

## Implemented in the Python snapshot

- Flask routes for the dashboard, camera stream, telemetry JSON, and timer settings.
- OpenCV local webcam capture.
- MediaPipe Face Mesh initialization and EAR calculation.
- Eye-state classification and a no-face timer.
- Optional PySerial connection to a configured serial port.
- Simulation telemetry when serial hardware is unavailable.
- Browser dashboard with a focus-score chart and device telemetry display.

## Not included in this archive

- ESP32-S3 firmware / Arduino source (`study_buddy.ino`).
- `board_config.h` or the OV2640 camera pin configuration.
- Firmware libraries, build configuration, and compiled firmware.
- Circuit diagram / wiring source files.
- A reproducible hardware integration test.

The report describes the embedded firmware and hardware behavior, but the corresponding source code was not present in the ZIP. Keep this distinction in mind when presenting or publishing the repository.

## Important differences between report and supplied Python host

1. **Camera transport:** the report describes JPEG image frames sent from the ESP32-S3 to the Python host over serial. The supplied `app.py` opens a local computer webcam using `cv2.VideoCapture(0)` instead.
2. **Serial baud rate:** the report describes 921600 baud. The supplied Python script originally opened `COM3` at 115200 baud. This repository keeps that current host default configurable.
3. **Serial message format:** the supplied Python host reads telemetry lines beginning with `E:` and sends one-byte eye-state values. Its settings endpoint sends an `S,<study>,<break>` line. The report describes other tokens and image delimiters. The firmware source is required to confirm and reconcile the protocol.
4. **Eye thresholds:** the report describes closed eyes below 0.25 for at least 2 seconds, drowsiness below 0.30, focus at or above 0.30, and no face after 20 seconds. The Python snapshot previously used different thresholds and a different no-face delay. The cleaned host aligns its EAR thresholds and no-face delay with the report, but hardware behavior still requires end-to-end validation.
5. **UI device status:** the original HTML hard-coded the ESP32 as connected. The cleaned dashboard now displays the hardware and camera status reported by the Python host.

## Important limitations

- Simulation values are synthetic and do not represent sensor measurements.
- The focus score is a simple demonstration score, not a validated attention metric.
- EAR can be affected by lighting, glasses, camera angle, individual eye shape, and face tracking quality.
- The app is not a medical device and must not be used to diagnose sleepiness or health conditions.
- The Flask application is a local development dashboard, not a production-ready web service.

## Recommended next development step

Add the ESP32-S3 firmware and board configuration to a separate `firmware/` directory, then define and document one serial protocol shared by both sides. Test the camera stream, sensor telemetry, physical buttons, LED/buzzer outputs, and study/break state machine on the actual hardware before describing the whole system as fully integrated.
