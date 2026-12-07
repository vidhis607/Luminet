import base64
import time
import traceback

import cv2
import numpy as np
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from pipeline import (
    enhance, detect_edges, estimate_depth, detect_objects,
    get_model, get_depth_model, get_yolo,
)
from metrics import brightness, entropy, psnr_ssim
from collision import collision_bp  # ADD-ON

app = Flask(__name__)
app.register_blueprint(collision_bp)  # ADD-ON
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # image + optional reference
MAX_SIDE = 1024  # big images are shrunk so processing stays fast on CPU


@app.errorhandler(413)
def too_large(e):
    return jsonify(error="Upload is too large. Maximum total size is 20 MB."), 413


@app.errorhandler(Exception)
def handle_error(e):
    if isinstance(e, HTTPException):
        return e
    traceback.print_exc()
    return jsonify(error=f"{type(e).__name__}: {e}"), 500


def to_data_url(image):
    """Turns an OpenCV image into text the browser can show in an <img> tag."""
    if image is None:
        return None
    ok, buffer = cv2.imencode(".png", image)
    return "data:image/png;base64," + base64.b64encode(buffer).decode("utf-8")


def limit_size(image):
    h, w = image.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        image = cv2.resize(image, (int(w * scale), int(h * scale)))
    return image


def read_image(file_storage):
    data = np.frombuffer(file_storage.read(), np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def run_stage(name, func, warnings):
    """Runs one stage. If it fails, we save a warning and carry on,
    so one broken stage does not stop the others."""
    start = time.time()
    try:
        return func(), round(time.time() - start, 3)
    except Exception as e:
        traceback.print_exc()
        warnings.append(f"{name} failed: {str(e)[:200]}")
        return None, None


def safe(func):
    """Runs a small calculation. Returns None if it fails."""
    try:
        return func()
    except Exception:
        traceback.print_exc()
        return None


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "message": "Luminet backend is running"})


@app.route("/api/process", methods=["POST"])
def process():
    if "image" not in request.files:
        return jsonify(error="No image was uploaded."), 400

    image = read_image(request.files["image"])
    if image is None:
        return jsonify(error="That file is not a valid image."), 400
    image = limit_size(image)

    reference = None
    if "reference" in request.files:
        reference = read_image(request.files["reference"])
        if reference is None:
            return jsonify(error="The reference file is not a valid image."), 400

    warnings = []

    # Load all models BEFORE timing, so speed numbers measure inference only.
    try:
        get_model()
    except FileNotFoundError as e:
        return jsonify(error=str(e)), 500
    for loader in (get_depth_model, get_yolo):
        try:
            loader()
        except Exception as e:
            warnings.append(f"Model loading failed: {str(e)[:200]}")

    # Enhancement is required: every other stage uses its result.
    t = time.time()
    try:
        enhanced = enhance(image)
    except Exception as e:
        traceback.print_exc()
        return jsonify(error=f"Enhancement failed: {e}"), 500
    enhance_time = round(time.time() - t, 3)

    edges, edge_time = run_stage("Edge detection", lambda: detect_edges(enhanced), warnings)
    depth_result, depth_time = run_stage("Depth estimation", lambda: estimate_depth(enhanced), warnings)
    after, yolo_time = run_stage("Object detection", lambda: detect_objects(enhanced), warnings)
    before, _ = run_stage("Object detection (original)", lambda: detect_objects(image), warnings)

    depth_map = depth_result[0] if depth_result else None
    depth_classes = depth_result[1] if depth_result else None
    depth_counts = depth_result[2] if depth_result else None

    # Pipeline time = the four stages (the extra YOLO run on the original is only for comparison)
    total = enhance_time + (edge_time or 0) + (depth_time or 0) + (yolo_time or 0)

    metrics = {
        "total_time": round(total, 3),
        "fps": round(1 / total, 2) if total else None,
        "enhance_fps": round(1 / enhance_time, 2) if enhance_time else None,
        "enhance_time": enhance_time,
        "edge_time": edge_time,
        "depth_time": depth_time,
        "yolo_time": yolo_time,
        "objects_before": before[1] if before else None,
        "objects_after": after[1] if after else None,
        "brightness_before": safe(lambda: brightness(image)),
        "brightness_after": safe(lambda: brightness(enhanced)),
        "entropy_before": safe(lambda: entropy(image)),
        "entropy_after": safe(lambda: entropy(enhanced)),
        "psnr": None, "ssim": None, "psnr_input": None, "ssim_input": None,
    }

    if reference is not None:
        res = safe(lambda: psnr_ssim(enhanced, reference))
        base = safe(lambda: psnr_ssim(image, reference))
        if res:
            metrics["psnr"], metrics["ssim"] = res
        if base:
            metrics["psnr_input"], metrics["ssim_input"] = base

    return jsonify(
        enhanced=to_data_url(enhanced),
        edges=to_data_url(edges),
        depth=to_data_url(depth_map),
        depth_classes=to_data_url(depth_classes),
        depth_counts=depth_counts,
        detected=to_data_url(after[0]) if after else None,
        has_reference=reference is not None,
        warnings=warnings,
        metrics=metrics,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)