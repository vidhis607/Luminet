import os
import cv2
import numpy as np
import torch
import torch.nn as nn

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "zero_dce.pth")


# ---------------- Enhancement (Zero-DCE) ----------------
# Copied from your lowlightenhancement.py, but only the model itself.
class EnhanceNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.relu = nn.ReLU(inplace=True)
        f = 32
        self.e_conv1 = nn.Conv2d(3, f, 3, 1, 1)
        self.e_conv2 = nn.Conv2d(f, f, 3, 1, 1)
        self.e_conv3 = nn.Conv2d(f, f, 3, 1, 1)
        self.e_conv4 = nn.Conv2d(f, f, 3, 1, 1)
        self.e_conv5 = nn.Conv2d(f * 2, f, 3, 1, 1)
        self.e_conv6 = nn.Conv2d(f * 2, f, 3, 1, 1)
        self.e_conv7 = nn.Conv2d(f * 2, 24, 3, 1, 1)

    def forward(self, x):
        x1 = self.relu(self.e_conv1(x))
        x2 = self.relu(self.e_conv2(x1))
        x3 = self.relu(self.e_conv3(x2))
        x4 = self.relu(self.e_conv4(x3))
        x5 = self.relu(self.e_conv5(torch.cat([x3, x4], 1)))
        x6 = self.relu(self.e_conv6(torch.cat([x2, x5], 1)))
        curves = torch.tanh(self.e_conv7(torch.cat([x1, x6], 1)))
        # 8 curve maps, applied one after another
        for r in torch.split(curves, 3, dim=1):
            x = x + r * (torch.pow(x, 2) - x)
        return x


_model = None  # loaded the first time it is needed, then reused


def get_model():
    global _model
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "Zero-DCE weights not found. Put the file at backend/models/zero_dce.pth"
            )
        model = EnhanceNet()
        state = torch.load(MODEL_PATH, map_location="cpu")
        state = {k.replace("module.", ""): v for k, v in state.items()}
        model.load_state_dict(state)
        model.eval()
        _model = model
    return _model


def enhance(image_bgr):
    """Takes a dark BGR image, returns the enhanced BGR image."""
    model = get_model()
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    tensor = torch.from_numpy(rgb).float().div(255).permute(2, 0, 1).unsqueeze(0)
    with torch.no_grad():
        out = model(tensor)
    out = out.squeeze(0).permute(1, 2, 0).clamp(0, 1).numpy()
    out = (out * 255).astype(np.uint8)
    return cv2.cvtColor(out, cv2.COLOR_RGB2BGR)


# ---------------- Edge detection ----------------
def detect_edges(image_bgr):
    """Canny edge detection. Returns a black and white edge image."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)  # removes noise before finding edges
    return cv2.Canny(blurred, 50, 150)


# ---------------- Depth estimation (MiDaS small) ----------------
_depth = None

# Depth is scaled to 0-1 (0 = far, 1 = near).
# Below FAR_LIMIT = Far, from NEAR_LIMIT upwards = Near, in between = Medium.
FAR_LIMIT = 0.33
NEAR_LIMIT = 0.66


def get_depth_model():
    global _depth
    if _depth is None:
        # Downloads the model the first time only (needs internet), then caches it
        model = torch.hub.load("intel-isl/MiDaS", "MiDaS_small", trust_repo=True)
        transforms = torch.hub.load("intel-isl/MiDaS", "transforms", trust_repo=True)
        model.eval()
        _depth = (model, transforms.small_transform)
    return _depth


def estimate_depth(image_bgr):
    """Returns (smooth depth map, Near/Medium/Far map, pixel counts)."""
    model, transform = get_depth_model()
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    with torch.no_grad():
        prediction = model(transform(rgb))
        prediction = torch.nn.functional.interpolate(
            prediction.unsqueeze(1), size=rgb.shape[:2], mode="bicubic", align_corners=False
        ).squeeze()
    depth = prediction.numpy().astype(np.float32)

    # Ignore the 2% most extreme pixels so one outlier cannot squash the whole map
    low, high = np.percentile(depth, (2, 98))
    norm = np.clip((depth - low) / (high - low + 1e-8), 0, 1)  # 0 = far, 1 = near
    norm = cv2.GaussianBlur(norm, (0, 0), 3)  # removes blocky noise

    # 1) Smooth depth map in the "plasma" colours (same as your Colab)
    depth_map = cv2.applyColorMap((norm * 255).astype(np.uint8), cv2.COLORMAP_PLASMA)

    # 2) Near / Medium / Far classes
    far = norm < FAR_LIMIT
    near = norm >= NEAR_LIMIT
    medium = ~far & ~near

    levels = np.zeros(norm.shape, np.uint8)  # far = purple
    levels[medium] = 127                      # medium = pink
    levels[near] = 255                        # near = yellow
    class_colour = cv2.applyColorMap(levels, cv2.COLORMAP_PLASMA)
    # Blend with the enhanced picture so the scene stays visible
    class_map = cv2.addWeighted(class_colour, 0.6, image_bgr, 0.4, 0)

    counts = {"far": int(far.sum()), "medium": int(medium.sum()), "near": int(near.sum())}
    return depth_map, class_map, counts


# ---------------- Object detection (YOLOv8n, same as your notebook) ----------------
_yolo = None


def get_yolo():
    global _yolo
    if _yolo is None:
        from ultralytics import YOLO
        _yolo = YOLO("yolov8n.pt")  # downloads automatically the first time (about 6 MB)
    return _yolo


def detect_objects(image_bgr, conf=0.25):
    """Returns (image with boxes drawn, number of objects found)."""
    model = get_yolo()
    result = model.predict(source=image_bgr, conf=conf, imgsz=640, verbose=False)[0]
    return result.plot(), len(result.boxes)