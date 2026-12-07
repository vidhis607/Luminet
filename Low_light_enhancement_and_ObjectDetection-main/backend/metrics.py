import cv2
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


def _gray(img_bgr):
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)


def brightness(img_bgr):
    """Average brightness, 0 (black) to 255 (white)."""
    return round(float(_gray(img_bgr).mean()), 1)


def entropy(img_bgr):
    """Information content in bits. Maximum for an 8-bit image is 8."""
    hist = cv2.calcHist([_gray(img_bgr)], [0], None, [256], [0, 256]).ravel()
    p = hist / hist.sum()
    p = p[p > 0]
    return round(float(-(p * np.log2(p)).sum()), 2)


def psnr_ssim(img_bgr, reference_bgr):
    """Compares an image with the normal-light reference. Returns (psnr_db, ssim)."""
    h, w = img_bgr.shape[:2]
    ref = cv2.resize(reference_bgr, (w, h))  # reference must be the same size
    psnr = peak_signal_noise_ratio(ref, img_bgr, data_range=255)
    ssim = structural_similarity(ref, img_bgr, channel_axis=2, data_range=255)
    psnr = round(float(psnr), 2) if np.isfinite(psnr) else None
    return psnr, round(float(ssim), 3)