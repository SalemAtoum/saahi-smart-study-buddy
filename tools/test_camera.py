"""Check whether a local webcam is available to the SAAHI host application."""

import cv2


def main() -> None:
    print("Searching for a camera...")
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        camera.release()
        print("Camera 0 is unavailable. Trying camera 1...")
        camera = cv2.VideoCapture(1)

    if not camera.isOpened():
        print("No camera could be opened.")
        camera.release()
        return

    print("Camera found. Press Q in the preview window to close.")
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                print("Failed to capture a frame.")
                break

            cv2.imshow("SAAHI Camera Test", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
