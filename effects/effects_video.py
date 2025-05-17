import cv2
import numpy as np
from PIL import Image

# --- Helper Functions for PIL <-> OpenCV Conversion ---
def pil_to_cv(pil_image):
    """Converts a PIL image to an OpenCV image (NumPy array) - BGR format."""
    pil_rgb = pil_image.convert('RGB')
    return np.array(pil_rgb)[:, :, ::-1].copy()

def cv_to_pil(cv_image):
    """Converts an OpenCV image (NumPy array - BGR) back to a PIL image."""
    return Image.fromarray(cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB))

# --- Effect Functions ---
def apply_vhs_scanlines_cv(pil_image, line_gap=4, line_alpha=0.3):
    cv_img_bgr = pil_to_cv(pil_image)
    h, w = cv_img_bgr.shape[:2]
    overlay = np.zeros((h, w, 3), dtype=cv_img_bgr.dtype)
    line_color_bgr = (0, 0, 0)
    for y in range(0, h, int(line_gap)):
        cv2.line(overlay, (0, y), (w, y), line_color_bgr, 1)
    
    beta = float(line_alpha)
    alpha = 1.0 - beta
    blended_img = cv2.addWeighted(cv_img_bgr, alpha, overlay, beta, 0)
    return cv_to_pil(blended_img)

def apply_vhs_color_degrade_cv(pil_image, saturation_factor=0.85, red_blue_shift=5, green_shift=-3):
    cv_img = pil_to_cv(pil_image)
    hsv = cv2.cvtColor(cv_img, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    s = np.clip(s * float(saturation_factor), 0, 255).astype(np.uint8)
    hsv_saturated = cv2.merge([h, s, v])
    cv_img_saturated = cv2.cvtColor(hsv_saturated, cv2.COLOR_HSV2BGR)

    b, g, r = cv2.split(cv_img_saturated)
    r_shifted = np.clip(r.astype(np.int16) + int(red_blue_shift), 0, 255).astype(np.uint8)
    b_shifted = np.clip(b.astype(np.int16) - int(red_blue_shift), 0, 255).astype(np.uint8)
    g_shifted = np.clip(g.astype(np.int16) + int(green_shift), 0, 255).astype(np.uint8)
    cv_img_shifted = cv2.merge([b_shifted, g_shifted, r_shifted])
    return cv_to_pil(cv_img_shifted)

def apply_vhs_luminance_noise_cv(pil_image, noise_amount=15):
    cv_img = pil_to_cv(pil_image)
    h, w, c = cv_img.shape
    noise_val = int(noise_amount)
    if noise_val <= 0: return pil_image # No noise if amount is zero or less

    noise = np.random.normal(0, noise_val / 3.0, (h, w, c)) 
    noisy_img_int16 = cv_img.astype(np.int16) + noise.astype(np.int16)
    noisy_img_uint8 = np.clip(noisy_img_int16, 0, 255).astype(np.uint8)
    return cv_to_pil(noisy_img_uint8)

def apply_vhs_soften_cv(pil_image, kernel_size=3):
    cv_img = pil_to_cv(pil_image)
    k_size = int(kernel_size)
    if k_size < 1: k_size = 1
    if k_size % 2 == 0: k_size +=1 
    blurred_img = cv2.GaussianBlur(cv_img, (k_size, k_size), 0)
    return cv_to_pil(blurred_img)