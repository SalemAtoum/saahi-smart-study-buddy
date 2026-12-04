"""SAAHI Smart Study Buddy - Python host prototype.

The current archive contains the Python host/web dashboard, but not the ESP32
firmware. Hardware serial communication is therefore optional and configurable.
"""

from __future__ import annotations

import atexit
import os
import threading
import time
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
import serial
from flask import Flask, Response, jsonify, render_template, request


app = Flask(__name__)

# ---------------------------------------------------------------------------
# Runtime configuration
# ---------------------------------------------------------------------------
def _camera_source() -> int | str:
    raw = os.getenv("SAHI_CAMERA_INDEX", "0").strip()
    try:
        return int(raw)
    except ValueError:
        return raw


CAMERA_SOURCE = _camera_source()
SERIAL_PORT = os.getenv("SAHI_SERIAL_PORT", "COM3").strip()
try:
    SERIAL_BAUD = int(os.getenv("SAHI_SERIAL_BAUD", "115200"))
except ValueError:
    SERIAL_BAUD = 115200

HOST = os.getenv("SAHI_HOST", "127.0.0.1").strip() or "127.0.0.1"
try:
    PORT = int(os.getenv("SAHI_PORT", "8080"))
except ValueError:
    PORT = 8080

# The checked-in host code originally used COM3 at 115200 baud. The project
# report describes 921600 baud and a different camera/serial framing protocol.
# Keep the current implementation's default explicit and configurable.
ser: serial.Serial | None = None
if SERIAL_PORT.lower() not in {"", "none", "disabled", "off"}:
    try:
        ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=0.1)
        time.sleep(2)
        print(f"[SAAHI] Serial connected: {SERIAL_PORT} @ {SERIAL_BAUD} baud")
    except (serial.SerialException, OSError, ValueError) as exc:
        ser = None
        print(f"[SAAHI] Serial unavailable; using simulation mode ({exc})")
else:
    print("[SAAHI] Serial disabled; using simulation mode")

cap = cv2.VideoCapture(CAMERA_SOURCE)
camera_lock = threading.Lock()
data_lock = threading.Lock()

shared_data: dict[str, Any] = {
    "ear": 0.30,
    "ai_state": 2,  # 0=eyes closed, 1=drowsy, 2=focused, 3=no face
    "time_left": "01:00",
    "is_break": False,
    "ldr": 2100,
    "pir": 1,
    "focus_score": 100,
    "study_duration": 60,
    "break_duration": 20,
    "hardware_connected": bool(ser and ser.is_open),
    "camera_connected": bool(cap and cap.isOpened()),
    "mode": "HARDWARE" if ser and ser.is_open else "SIMULATION",
    "ai_available": True,
}


def _snapshot() -> dict[str, Any]:
    with data_lock:
        data = dict(shared_data)
    data["hardware_connected"] = bool(ser and ser.is_open)
    data["camera_connected"] = bool(cap and cap.isOpened())
    data["mode"] = "HARDWARE" if data["hardware_connected"] else "SIMULATION"
    return data


def _update_shared(**values: Any) -> None:
    with data_lock:
        shared_data.update(values)


def _calculate_ear(eye_indices: list[int], landmarks: list[tuple[int, int]]) -> float:
    """Calculate Eye Aspect Ratio from six eye landmarks."""
    vertical_1 = np.linalg.norm(
        np.asarray(landmarks[eye_indices[1]]) - np.asarray(landmarks[eye_indices[5]])
    )
    vertical_2 = np.linalg.norm(
        np.asarray(landmarks[eye_indices[2]]) - np.asarray(landmarks[eye_indices[4]])
    )
    horizontal = np.linalg.norm(
        np.asarray(landmarks[eye_indices[0]]) - np.asarray(landmarks[eye_indices[3]])
    )
    if horizontal <= 1e-6:
        return 0.0
    return float((vertical_1 + vertical_2) / (2.0 * horizontal))


def generate_frames():
    """Read the local webcam and stream annotated JPEG frames to the dashboard."""
    left_eye = [362, 385, 387, 263, 373, 380]
    right_eye = [33, 160, 158, 133, 153, 144]

    face_mesh = None
    ai_enabled = False
    try:
        face_mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        ai_enabled = True
        _update_shared(ai_available=True)
    except Exception as exc:
        print(f"[SAAHI] MediaPipe initialization failed: {exc}")
        _update_shared(ai_available=False)

    no_face_started: float | None = None
    eyes_closed_started: float | None = None
    last_state = -1

    try:
        while True:
            if cap is None or not cap.isOpened():
                frame = np.zeros((360, 640, 3), dtype=np.uint8)
                cv2.putText(
                    frame,
                    "CAMERA NOT AVAILABLE",
                    (90, 185),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (0, 190, 255),
                    2,
                )
                success = True
            else:
                with camera_lock:
                    success, frame = cap.read()

            if not success or frame is None:
                time.sleep(0.05)
                continue

            frame = cv2.flip(frame, 1)
            height, width = frame.shape[:2]
            current_state = 2
            now = time.time()

            if ai_enabled and face_mesh is not None:
                try:
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    results = face_mesh.process(rgb_frame)

                    if results.multi_face_landmarks:
                        no_face_started = None
                        face_points = [
                            (int(point.x * width), int(point.y * height))
                            for point in results.multi_face_landmarks[0].landmark
                        ]

                        left_ear = _calculate_ear(left_eye, face_points)
                        right_ear = _calculate_ear(right_eye, face_points)
                        average_ear = (left_ear + right_ear) / 2.0
                        _update_shared(ear=average_ear)

                        # Match the thresholds described in the project report:
                        # closed eyes (<0.25 for 2 s), drowsy (<0.30), focused (>=0.30).
                        if average_ear < 0.25:
                            if eyes_closed_started is None:
                                eyes_closed_started = now
                            if now - eyes_closed_started >= 2.0:
                                current_state = 0
                                label = "EYES CLOSED"
                                color = (79, 76, 255)
                            else:
                                current_state = 1
                                label = "DROWSY"
                                color = (0, 196, 241)
                        elif average_ear < 0.30:
                            eyes_closed_started = None
                            current_state = 1
                            label = "DROWSY"
                            color = (0, 196, 241)
                        else:
                            eyes_closed_started = None
                            current_state = 2
                            label = "FOCUSED"
                            color = (0, 255, 148)

                        cv2.putText(
                            frame,
                            f"STATUS: {label}",
                            (30, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.9,
                            color,
                            2,
                        )
                    else:
                        eyes_closed_started = None
                        if no_face_started is None:
                            no_face_started = now

                        elapsed = now - no_face_started
                        if elapsed >= 20:
                            current_state = 3
                            label = "NO FACE DETECTED"
                            color = (79, 76, 255)
                        else:
                            current_state = 1
                            label = f"FACE NOT DETECTED - {20 - int(elapsed)}s"
                            color = (0, 196, 241)

                        cv2.putText(
                            frame,
                            label,
                            (30, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.8,
                            color,
                            2,
                        )
                except Exception as exc:
                    cv2.putText(
                        frame,
                        "AI FRAME PROCESSING ERROR",
                        (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 196, 241),
                        2,
                    )
                    print(f"[SAAHI] Frame processing error: {exc}")
            else:
                cv2.putText(
                    frame,
                    "CAMERA FEED ONLY - AI UNAVAILABLE",
                    (30, 50),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 196, 241),
                    2,
                )

            _update_shared(ai_state=current_state)

            if current_state != last_state and ser and ser.is_open:
                try:
                    ser.write(bytes([current_state]))
                    last_state = current_state
                except (serial.SerialException, OSError) as exc:
                    print(f"[SAAHI] Serial write failed: {exc}")

            encoded, buffer = cv2.imencode(
                ".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85]
            )
            if encoded:
                frame_bytes = buffer.tobytes()
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + frame_bytes
                    + b"\r\n"
                )
    finally:
        if face_mesh is not None:
            face_mesh.close()


def simulation_loop() -> None:
    """Provide demo telemetry while the ESP32 serial link is unavailable."""
    is_break = False
    remaining = 60
    last_durations = (60, 20)
    score = 100

    while True:
        snapshot = _snapshot()

        if ser is None or not ser.is_open:
            study_duration = int(snapshot["study_duration"])
            break_duration = int(snapshot["break_duration"])
            if (study_duration, break_duration) != last_durations:
                remaining = break_duration if is_break else study_duration
                last_durations = (study_duration, break_duration)

            remaining -= 1
            if remaining <= 0:
                is_break = not is_break
                remaining = break_duration if is_break else study_duration

            state = int(snapshot["ai_state"])
            pir_value = 1 if state in (1, 2) else 0
            score += 1 if state == 2 else -3
            score = max(0, min(100, score))

            _update_shared(
                time_left=f"{remaining // 60:02d}:{remaining % 60:02d}",
                is_break=is_break,
                ldr=int(np.random.randint(1900, 2301)),
                pir=pir_value,
                focus_score=score,
                hardware_connected=False,
                mode="SIMULATION",
            )
        else:
            try:
                if ser.in_waiting > 0:
                    line = ser.readline().decode("utf-8", errors="replace").strip()
                    # Current prototype telemetry format:
                    # E:<ldr>,<pir>,<MM:SS>,<is_break:0|1>,<focus_score>
                    if line.startswith("E:"):
                        values = line[2:].split(",")
                        if len(values) == 5:
                            _update_shared(
                                ldr=int(values[0]),
                                pir=int(values[1]),
                                time_left=values[2],
                                is_break=values[3] == "1",
                                focus_score=max(0, min(100, int(values[4]))),
                                hardware_connected=True,
                                mode="HARDWARE",
                            )
            except (ValueError, serial.SerialException, OSError) as exc:
                print(f"[SAAHI] Serial telemetry error: {exc}")

        time.sleep(1)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-store"},
    )


@app.route("/api/data")
def get_data():
    return jsonify(_snapshot())


@app.route("/api/settings", methods=["POST"])
def update_settings():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"status": "error", "message": "Expected a JSON object"}), 400

    try:
        study_time = int(payload.get("study_time"))
        break_time = int(payload.get("break_time"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Times must be whole numbers"}), 400

    if not (1 <= study_time <= 7200 and 1 <= break_time <= 3600):
        return jsonify(
            {
                "status": "error",
                "message": "Study time must be 1-7200 seconds and break time 1-3600 seconds",
            }
        ), 400

    _update_shared(study_duration=study_time, break_duration=break_time)

    if ser and ser.is_open:
        try:
            # This command is part of the current prototype protocol and must
            # be matched by the ESP32 firmware before hardware control is used.
            ser.write(f"S,{study_time},{break_time}\n".encode("ascii"))
        except (serial.SerialException, OSError) as exc:
            return jsonify({"status": "error", "message": str(exc)}), 503

    return jsonify({"status": "success"})


def _cleanup() -> None:
    if cap is not None:
        cap.release()
    if ser and ser.is_open:
        ser.close()


atexit.register(_cleanup)


if __name__ == "__main__":
    worker = threading.Thread(target=simulation_loop, daemon=True, name="sahi-telemetry")
    worker.start()
    print(f"[SAAHI] Dashboard: http://{HOST}:{PORT}")
    print(f"[SAAHI] Mode: {'HARDWARE' if ser and ser.is_open else 'SIMULATION'}")
    app.run(host=HOST, port=PORT, debug=False, threaded=True)
