"""
Low-light enhancement (Zero-DCE) -> 3 outputs: Enhanced | Depth | Glowing edges
plus YOLO detection below.
Run:  python -m streamlit run app_v3.py
Needs: Epoch99.pth in the same folder.
"""
import os
import glob

import cv2 as cv
import numpy as np
import pandas as pd
import streamlit as st
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
IMG_EXT = ("*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG")
NEON = [(0, 255, 255), (255, 0, 255), (0, 255, 120), (255, 200, 0),
        (255, 60, 60), (120, 120, 255), (255, 120, 0), (180, 255, 0)]


# ---------------- Zero-DCE ----------------
class enhance_net_nopool(nn.Module):
    def __init__(self):
        super().__init__()
        self.relu = nn.ReLU(inplace=True)
        f = 32
        self.e_conv1 = nn.Conv2d(3, f, 3, 1, 1, bias=True)
        self.e_conv2 = nn.Conv2d(f, f, 3, 1, 1, bias=True)
        self.e_conv3 = nn.Conv2d(f, f, 3, 1, 1, bias=True)
        self.e_conv4 = nn.Conv2d(f, f, 3, 1, 1, bias=True)
        self.e_conv5 = nn.Conv2d(f * 2, f, 3, 1, 1, bias=True)
        self.e_conv6 = nn.Conv2d(f * 2, f, 3, 1, 1, bias=True)
        self.e_conv7 = nn.Conv2d(f * 2, 24, 3, 1, 1, bias=True)

    def forward(self, x):
        x1 = self.relu(self.e_conv1(x))
        x2 = self.relu(self.e_conv2(x1))
        x3 = self.relu(self.e_conv3(x2))
        x4 = self.relu(self.e_conv4(x3))
        x5 = self.relu(self.e_conv5(torch.cat([x3, x4], 1)))
        x6 = self.relu(self.e_conv6(torch.cat([x2, x5], 1)))
        x_r = torch.tanh(self.e_conv7(torch.cat([x1, x6], 1)))
        r1, r2, r3, r4, r5, r6, r7, r8 = torch.split(x_r, 3, dim=1)
        x = x + r1 * (torch.pow(x, 2) - x)
        x = x + r2 * (torch.pow(x, 2) - x)
        x = x + r3 * (torch.pow(x, 2) - x)
        e1 = x + r4 * (torch.pow(x, 2) - x)
        x = e1 + r5 * (torch.pow(e1, 2) - e1)
        x = x + r6 * (torch.pow(x, 2) - x)
        x = x + r7 * (torch.pow(x, 2) - x)
        e2 = x + r8 * (torch.pow(x, 2) - x)
        return e1, e2, torch.cat([r1, r2, r3, r4, r5, r6, r7, r8], 1)


@st.cache_resource
def load_dce():
    net = enhance_net_nopool().to(DEVICE)
    net.load_state_dict(torch.load("Epoch99.pth", map_location=DEVICE))
    return net.eval()


@st.cache_resource
def load_yolo(weights):
    from ultralytics import YOLO
    return YOLO(weights)


@st.cache_resource
def load_depth():
    """MiDaS small via torch.hub (needs: pip install timm). No transformers/regex."""
    model = torch.hub.load("intel-isl/MiDaS", "MiDaS_small", trust_repo=True)
    tfm = torch.hub.load("intel-isl/MiDaS", "transforms", trust_repo=True).small_transform
    return model.to(DEVICE).eval(), tfm


def enhance(pil_img, net):
    arr = np.asarray(pil_img.convert("RGB")) / 255.0
    t = torch.from_numpy(arr).float().permute(2, 0, 1).unsqueeze(0).to(DEVICE)
    with torch.no_grad():
        _, out, _ = net(t)
    out = out.squeeze(0).permute(1, 2, 0).cpu().numpy()
    return (np.clip(out, 0, 1) * 255).astype("uint8")  # RGB


def estimate_depth(rgb, pipe):
    """Closeness map in [0,1]: 1 = nearest, 0 = farthest (relative, not metres)."""
    model, tfm = pipe
    with torch.no_grad():
        pred = model(tfm(rgb).to(DEVICE))
        while pred.dim() < 4:
            pred = pred.unsqueeze(0 if pred.dim() == 2 else 1)
        pred = F.interpolate(pred, size=rgb.shape[:2],
                             mode="bicubic", align_corners=False)
    d = pred.squeeze().cpu().numpy()
    return (d - d.min()) / (d.max() - d.min() + 1e-8)


def near_far(v):
    return "near" if v > 0.66 else ("mid" if v > 0.33 else "far")


def make_glow(line_layer):
    """line_layer: HxWx3 uint8 of bright thin lines on black -> neon glow on black."""
    f = line_layer.astype(np.float32)
    glow = f.copy()
    for sigma, gain in ((2, 1.0), (6, 1.4), (14, 1.8)):
        glow += cv.GaussianBlur(f, (0, 0), sigma) * gain
    return np.clip(glow, 0, 255).astype("uint8")


def canny_glow(rgb, lo, hi, color=(0, 255, 255)):
    gray = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    gray = cv.GaussianBlur(gray, (5, 5), 0)
    edges = cv.Canny(gray, lo, hi)
    layer = np.zeros_like(rgb)
    layer[edges > 0] = color
    return make_glow(layer)


def yolo_outline_glow(res, shape):
    layer = np.zeros((shape[0], shape[1], 3), np.uint8)
    if res.masks is None:
        return make_glow(layer), 0
    for poly, cls in zip(res.masks.xy, res.boxes.cls.tolist()):
        if len(poly) < 3:
            continue
        col = NEON[int(cls) % len(NEON)]
        cv.polylines(layer, [poly.astype(np.int32)], True, col, 2)
    return make_glow(layer), len(res.masks.xy)


# ---------------- UI ----------------
st.set_page_config(layout="wide")
st.title("Low Light Enhancement + Depth + Glowing Edges + YOLO")
st.caption(f"Running on: {DEVICE}")

folder = st.text_input("Path to your image folder")

a, b, c = st.columns(3)
edge_mode = a.radio("Edge style", ["Canny glow", "YOLO object outlines glow"])
conf = b.slider("YOLO confidence (Colab used 0.40)", 0.05, 0.9, 0.25, 0.05)
denoise = c.checkbox("Denoise enhanced image", value=False)

d1, d2, d3 = st.columns(3)
detect_w = d1.text_input("Detection weights (name or your trained .pt)", "yolov8s.pt")
canny_lo = d2.slider("Canny low threshold", 10, 200, 60)
canny_hi = d3.slider("Canny high threshold", 50, 400, 150)
iou = st.slider("YOLO IoU (Colab used 0.45)", 0.1, 0.9, 0.45, 0.05)

if folder:
    if not os.path.isdir(folder):
        st.error("Folder not found.")
        st.stop()
    files = sorted(sum((glob.glob(os.path.join(folder, e)) for e in IMG_EXT), []))
    if not files:
        st.warning("No jpg/jpeg/png images in that folder.")
        st.stop()

    names = [os.path.basename(f) for f in files]
    chosen = st.multiselect("Pick images", names, default=names[:1])

    if st.button("Run") and chosen:
        dce = load_dce()
        yolo = load_yolo(detect_w)
        try:
            depth_pipe = load_depth()
        except Exception as e:
            depth_pipe = None
            st.warning(f"Depth model could not load, continuing without depth. ({type(e).__name__}: {e})")
        seg = load_yolo("yolov8s-seg.pt") if edge_mode.startswith("YOLO") else None

        for name in chosen:
            st.subheader(name)
            original = Image.open(os.path.join(folder, name)).convert("RGB")

            with st.spinner("Enhancing, estimating depth, finding edges, detecting..."):
                enh = enhance(original, dce)
                if denoise:
                    enh = cv.fastNlMeansDenoisingColored(enh, None, 10, 10, 7, 21)
                enh_bgr = cv.cvtColor(enh, cv.COLOR_RGB2BGR)

                # depth
                if depth_pipe is not None:
                    closeness = estimate_depth(enh, depth_pipe)
                else:
                    closeness = np.zeros(enh.shape[:2], np.float32)
                depth_vis = cv.cvtColor(
                    cv.applyColorMap((closeness * 255).astype("uint8"), cv.COLORMAP_INFERNO),
                    cv.COLOR_BGR2RGB)

                # edges
                if seg is not None:
                    seg_res = seg.predict(enh_bgr, conf=conf, iou=iou, imgsz=640, verbose=False)[0]
                    edge_img, n_edge = yolo_outline_glow(seg_res, enh.shape)
                    edge_cap = f"Glowing YOLO outlines ({n_edge} objects)"
                else:
                    edge_img = canny_glow(enh, canny_lo, canny_hi)
                    edge_cap = "Glowing edges (Canny)"

                # detection
                res = yolo.predict(enh_bgr, conf=conf, iou=iou, imgsz=640, verbose=False)[0]
                det_rgb = cv.cvtColor(res.plot(), cv.COLOR_BGR2RGB)
                rows = []
                for bx in res.boxes:
                    x1, y1, x2, y2 = [int(v) for v in bx.xyxy[0].tolist()]
                    patch = closeness[max(y1, 0):y2, max(x1, 0):x2]
                    cl = float(np.median(patch)) if patch.size else 0.0
                    rows.append({
                        "object": res.names[int(bx.cls[0])],
                        "confidence": round(float(bx.conf[0]), 2),
                        "closeness (0-1)": round(cl, 2),
                        "distance": near_far(cl) if depth_pipe is not None else "n/a",
                    })

            o1, o2, o3 = st.columns(3)
            o1.image(enh, caption="1. Enhanced image", width="stretch")
            o2.image(depth_vis, caption="2. Depth estimation (bright = near)", width="stretch")
            o3.image(edge_img, caption="3. " + edge_cap, width="stretch")

            st.image(det_rgb, caption=f"YOLO detection ({len(rows)} objects)", width="stretch")
            if rows:
                st.dataframe(pd.DataFrame(rows), width="stretch")
            else:
                st.info("No objects detected. Lower the YOLO confidence slider.")
            with st.expander("Show original input"):
                st.image(original, width="stretch")
