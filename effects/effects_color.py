from PIL import Image, ImageEnhance, ImageOps

def apply_grayscale(image_pil, **kwargs):
    """Converts image to grayscale."""
    return ImageOps.grayscale(image_pil.convert("RGB"))

def apply_brightness(image_pil, factor=1.0):
    """Adjusts image brightness."""
    enhancer = ImageEnhance.Brightness(image_pil)
    return enhancer.enhance(float(factor))

def apply_sepia(image_pil, intensity=30):
    """Applies a sepia tone to the image. Intensity is how much to tint towards sepia."""
    img = image_pil.convert("RGB")
    width, height = img.size
    pixels = img.load()
    intensity = int(intensity)

    for py in range(height):
        for px in range(width):
            r, g, b = img.getpixel((px, py))
            
            tr = int(0.393 * r + 0.769 * g + 0.189 * b)
            tg = int(0.349 * r + 0.686 * g + 0.168 * b)
            tb = int(0.272 * r + 0.534 * g + 0.131 * b)

            sr = min(255, tr + intensity)
            sg = min(255, tg + intensity // 2) 
            sb = b 
            pixels[px, py] = (sr, sg, sb)
    return img