"""Extract evenly-spaced frames from a video file as base64-encoded JPEGs."""
import base64
from pathlib import Path

import cv2
import numpy as np


def extract_frames(video_path: str, max_frames: int = 5) -> list[str]:
    """Return up to max_frames base64 JPEG strings from the video."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return []

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total == 0:
        cap.release()
        return []

    indices = [int(i * total / max_frames) for i in range(max_frames)]
    frames_b64: list[str] = []

    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if not ret:
            continue
        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        frames_b64.append(base64.b64encode(buf.tobytes()).decode("utf-8"))

    cap.release()
    return frames_b64


def image_file_to_b64(image_path: str) -> str:
    """Convert any image file (JPEG/PNG) to base64 string."""
    with open(image_path, "rb") as f:
        data = f.read()
    ext = Path(image_path).suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return base64.b64encode(data).decode("utf-8")
    # Convert PNG/other to JPEG via OpenCV
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return base64.b64encode(data).decode("utf-8")
    _, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(buf.tobytes()).decode("utf-8")
