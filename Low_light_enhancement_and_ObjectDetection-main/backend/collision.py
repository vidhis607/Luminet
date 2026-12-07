import base64
import time
import traceback

import cv2
import numpy as np
import torch
from flask import Blueprint, jsonify, request

from pipeline import enhance, get_model, get_depth_model, get_yolo

# ADD-ON: collision-risk warning. It has its own route (/api/collision)
# and does not change anything in the original Luminet pipeline.
# This is an experimental proximity indicator, NOT a validated safety system.
collision_bp = Blueprint("collision", __name__)

MAX_SIDE = 1024
FRIENDLY = {
    "person": "Pedestrian", "bicycle": "Cyclist", "motorcycle": "Motorcycle",
    "car": "Car", "bus": "Bus", "truck": "Truck",
}

# ---- Tuning values (change these, save, and test again) ----
VERY_CLOSE_HEIGHT = 0.30  # box taller than 30% of the image height = very close
CLOSE_HEIGHT = 0.15       # box taller than 15% of the image height = close
NEAR_DEPTH = 0.60         # depth cue (0 far, 1 near): at or above this = close ...
DEPTH_MIN_HEIGHT = 0.10   # ... but only if the box is at least 10% of the height
PATH_LEFT = 0.25          # the middle half of the image is the driving path
PATH_RIGHT = 0.75
DEBUG_LABELS = True       # prints depth (d) and height (h) on each box while you tune

RED, ORANGE, GREEN = (0, 0, 255), (0, 165, 255), (0, 200, 0)  # BGR colours


def to_data_url(image):
    ok, buffer = cv2.imencode(".png", image)
    return "data:image/png;base64," + base64.b64encode(buffer).decode("utf-8")


def limit_size(image):
    h, w = image.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        image = cv2.resize(image, (int(w * scale), int(h * scale)))
    return image


def depth_0_to_1(image_bgr):
    """Relative depth for every pixel: 0 = far, 1 = near."""
    model, transform = get_depth_model()
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    with torch.no_grad():
        prediction = model(transform(rgb))
        prediction = torch.nn.functional.interpolate(
            prediction.unsqueeze(1), size=rgb.shape[:2], mode="bicubic", align_corners=False
        ).squeeze()
    depth = prediction.numpy().astype(np.float32)
    low, high = np.percentile(depth, (2, 98))
    norm = np.clip((depth - low) / (high - low + 1e-8), 0, 1)
    return cv2.GaussianBlur(norm, (0, 0), 3)


def draw_label(img, text, x, y, colour):
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    y = max(y, th + 6)
    cv2.rectangle(img, (x, y - th - 6), (x + tw + 6, y), colour, -1)
    cv2.putText(img, text, (x + 3, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)


def assess(image_bgr, yolo_result, norm_depth):
    """Returns (image with risk boxes, warnings, high, caution, safe)."""
    h, w = image_bgr.shape[:2]
    drawn = image_bgr.copy()
    for fx in (PATH_LEFT, PATH_RIGHT):  # thin lines showing the driving path
        cv2.line(drawn, (int(fx * w), 0), (int(fx * w), h), (255, 255, 255), 1)

    items, high, caution, safe = [], 0, 0, 0
    for box in yolo_result.boxes:
        name = yolo_result.names[int(box.cls[0])]
        if name not in FRIENDLY:
            continue
        x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
        x1, y1, x2, y2 = max(x1, 0), max(y1, 0), min(x2, w - 1), min(y2, h - 1)
        if x2 <= x1 or y2 <= y1:
            continue

        depth_in_box = float(np.median(norm_depth[y1:y2, x1:x2]))
        height_ratio = (y2 - y1) / h
        centre_x = ((x1 + x2) / 2) / w
        in_path = PATH_LEFT <= centre_x <= PATH_RIGHT

        # Size is the main cue; depth is only a helper
        very_close = height_ratio >= VERY_CLOSE_HEIGHT
        close = (
            very_close
            or height_ratio >= CLOSE_HEIGHT
            or (depth_in_box >= NEAR_DEPTH and height_ratio >= DEPTH_MIN_HEIGHT)
        )

        label = FRIENDLY[name]
        if in_path and very_close:
            level, colour, tag = "high", RED, "HIGH RISK"
            items.append({"level": "high", "text": f"{label} directly ahead and very close"})
            high += 1
        elif in_path and close:
            level, colour, tag = "caution", ORANGE, "CAUTION"
            items.append({"level": "caution", "text": f"{label} ahead and getting close"})
            caution += 1
        elif very_close:
            level, colour, tag = "caution", ORANGE, "CAUTION"
            items.append({"level": "caution", "text": f"{label} very close beside the vehicle"})
            caution += 1
        else:
            level, colour, tag = "safe", GREEN, "safe"
            safe += 1

        text = f"{label} {tag}"
        if DEBUG_LABELS:
            text += f" d={depth_in_box:.2f} h={height_ratio * 100:.0f}%"
        cv2.rectangle(drawn, (x1, y1), (x2, y2), colour, 1 if level == "safe" else 3)
        draw_label(drawn, text, x1, y1, colour)

    items.sort(key=lambda i: 0 if i["level"] == "high" else 1)
    return drawn, items, high, caution, safe


@collision_bp.route("/api/collision", methods=["POST"])
def collision():
    if "image" not in request.files:
        return jsonify(error="No image was uploaded."), 400
    data = np.frombuffer(request.files["image"].read(), np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        return jsonify(error="That file is not a valid image."), 400
    image = limit_size(image)

    # Load models first so the timing below measures only the work itself
    try:
        get_model()
        get_depth_model()
        yolo = get_yolo()
    except FileNotFoundError as e:
        return jsonify(error=str(e)), 500
    except Exception as e:
        traceback.print_exc()
        return jsonify(error=f"Could not load models: {e}"), 500

    try:
        start = time.time()
        enhanced = enhance(image)  # same Zero-DCE as the main pipeline
        result = yolo.predict(source=enhanced, conf=0.25, imgsz=640, verbose=False)[0]
        norm = depth_0_to_1(enhanced)
        drawn, items, high, caution, safe = assess(enhanced, result, norm)
        elapsed = round(time.time() - start, 3)
    except Exception as e:
        traceback.print_exc()
        return jsonify(error=f"Collision check failed: {e}"), 500

    return jsonify(
        image=to_data_url(drawn),
        items=items,
        high=high,
        caution=caution,
        checked=high + caution + safe,
        time=elapsed,
    )