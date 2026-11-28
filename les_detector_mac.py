#!/usr/bin/env python3
"""
Mac/OpenCV version of the LES detector.

It averages several webcam frames, measures the grayscale brightness inside a
region of interest, then classifies the light as ON, OFF, or UNCERTAIN.
"""

import argparse
import sys
import time

import cv2
import numpy as np


def parse_roi(roi_str):
    try:
        x, y, w, h = [int(v) for v in roi_str.split(",")]
        return (x, y, w, h)
    except Exception as exc:
        raise argparse.ArgumentTypeError(
            "ROI must be 'x,y,w,h', for example --roi 140,90,40,40"
        ) from exc


def open_camera(index, resolution):
    cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise RuntimeError(
            f"Could not open camera index {index}. On macOS, check System "
            "Settings > Privacy & Security > Camera and allow Terminal/Codex."
        )

    width, height = resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    time.sleep(0.5)
    return cap


def grab_frame(cap):
    ok, frame = cap.read()
    if not ok or frame is None:
        raise RuntimeError("Camera opened, but no frame was returned.")
    return frame


def capture_averaged_frame(cap, n_frames=5, delay=0.05):
    frames = []
    for _ in range(n_frames):
        frames.append(grab_frame(cap).astype(np.float32))
        if delay:
            time.sleep(delay)
    avg = np.mean(frames, axis=0)
    return np.clip(avg, 0, 255).astype(np.uint8)


def classify_led(avg_frame, roi, on_threshold=140, off_threshold=90):
    x, y, w, h = roi
    crop = avg_frame[y:y + h, x:x + w]
    if crop.size == 0:
        raise ValueError(f"ROI {roi} is out of bounds for frame size {avg_frame.shape[:2]}")

    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    mean_brightness = float(np.mean(gray))

    if mean_brightness >= on_threshold:
        state = "ON"
    elif mean_brightness <= off_threshold:
        state = "OFF"
    else:
        state = "UNCERTAIN"

    return state, mean_brightness


def save_calibration_frame(cap, n_frames):
    avg = capture_averaged_frame(cap, n_frames=n_frames)
    overlay = avg.copy()
    height, width = overlay.shape[:2]

    for gx in range(0, width, 20):
        cv2.line(overlay, (gx, 0), (gx, height), (0, 255, 0), 1)
        cv2.putText(overlay, str(gx), (gx + 1, 10), cv2.FONT_HERSHEY_PLAIN, 0.7, (0, 255, 0), 1)
    for gy in range(0, height, 20):
        cv2.line(overlay, (0, gy), (width, gy), (0, 255, 0), 1)
        cv2.putText(overlay, str(gy), (1, gy + 10), cv2.FONT_HERSHEY_PLAIN, 0.7, (0, 255, 0), 1)

    out_path = "calibration_frame.png"
    cv2.imwrite(out_path, overlay)
    print(f"Saved {out_path}. Pick x,y,w,h around the light, then rerun with --roi.")


def main():
    parser = argparse.ArgumentParser(description="Classify whether a light is on using a Mac webcam.")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV camera index, default 0.")
    parser.add_argument("--roi", type=parse_roi, default=None, help="Region of interest as x,y,w,h.")
    parser.add_argument("--frames", type=int, default=5, help="Frames to average per reading.")
    parser.add_argument("--frame-delay", type=float, default=0.05, help="Delay between frames.")
    parser.add_argument("--resolution", default="320x240", help="Capture resolution WxH.")
    parser.add_argument("--on-threshold", type=float, default=140, help="Brightness at/above which state is ON.")
    parser.add_argument("--off-threshold", type=float, default=90, help="Brightness at/below which state is OFF.")
    parser.add_argument("--loop", action="store_true", help="Run continuously.")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between loop readings.")
    parser.add_argument("--calibrate", action="store_true", help="Save a grid-overlay snapshot.")
    parser.add_argument("--save-debug", action="store_true", help="Save averaged frame with ROI box.")
    args = parser.parse_args()

    try:
        width, height = [int(v) for v in args.resolution.lower().split("x")]
    except Exception:
        print("Invalid --resolution, expected WxH like 320x240", file=sys.stderr)
        sys.exit(1)

    cap = open_camera(args.camera, (width, height))
    print(f"Camera index: {args.camera}, requested resolution: {(width, height)}")

    try:
        if args.calibrate:
            save_calibration_frame(cap, args.frames)
            return

        if args.roi is None:
            print("Error: --roi is required unless using --calibrate", file=sys.stderr)
            sys.exit(1)

        last_state = None
        while True:
            avg = capture_averaged_frame(cap, n_frames=args.frames, delay=args.frame_delay)
            state, brightness = classify_led(
                avg,
                args.roi,
                on_threshold=args.on_threshold,
                off_threshold=args.off_threshold,
            )
            ts = time.strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{ts}] LES is {state} (mean brightness={brightness:.1f}, frames_averaged={args.frames})")

            if args.save_debug:
                debug = avg.copy()
                x, y, w, h = args.roi
                cv2.rectangle(debug, (x, y), (x + w, y + h), (0, 0, 255), 2)
                cv2.imwrite("debug_last_reading.png", debug)

            if not args.loop:
                return
            if state != last_state:
                print(f"  -> state changed: {last_state} -> {state}")
                last_state = state
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        cap.release()


if __name__ == "__main__":
    main()
