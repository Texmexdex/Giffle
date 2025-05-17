from PIL import Image, ImageDraw
import numpy as np

def generate_static_color_frames(num_frames=20, width=320, height=240, 
                                 color_r=128, color_g=128, color_b=128, **kwargs):
    """Generates a list of PIL Image objects, all of the same static color."""
    frames = []
    color = (int(color_r), int(color_g), int(color_b))
    num_frames = int(num_frames)
    width = int(width)
    height = int(height)

    if num_frames <=0 or width <=0 or height <=0:
        return [] # Invalid parameters

    for _ in range(num_frames):
        img = Image.new("RGB", (width, height), color)
        frames.append(img)
    return frames # Returns a list of PIL images


def generate_gradient_wipe_frames(num_frames=30, width=320, height=240,
                                  start_r=255, start_g=0, start_b=0,
                                  end_r=0, end_g=0, end_b=255,
                                  direction="Horizontal", **kwargs):
    """Generates frames of a gradient wipe between two colors."""
    frames = []
    start_color = np.array([int(start_r), int(start_g), int(start_b)], dtype=np.float32)
    end_color = np.array([int(end_r), int(end_g), int(end_b)], dtype=np.float32)
    num_frames = int(num_frames)
    width = int(width)
    height = int(height)

    if num_frames <=0 or width <=0 or height <=0:
        return []

    for i in range(num_frames):
        img = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(img)
        
        progress = i / (num_frames - 1) if num_frames > 1 else 1.0 # 0.0 to 1.0

        if direction.lower() == "horizontal":
            wipe_position = int(progress * width)
            # Draw start color part
            if wipe_position > 0:
                current_start_color_pil = tuple(start_color.astype(np.uint8))
                draw.rectangle([0, 0, wipe_position, height], fill=current_start_color_pil)
            # Draw end color part
            if wipe_position < width:
                current_end_color_pil = tuple(end_color.astype(np.uint8))
                draw.rectangle([wipe_position, 0, width, height], fill=current_end_color_pil)
        
        elif direction.lower() == "vertical":
            wipe_position = int(progress * height)
            # Draw start color part
            if wipe_position > 0:
                current_start_color_pil = tuple(start_color.astype(np.uint8))
                draw.rectangle([0, 0, width, wipe_position], fill=current_start_color_pil)
            # Draw end color part
            if wipe_position < height:
                current_end_color_pil = tuple(end_color.astype(np.uint8))
                draw.rectangle([0, wipe_position, width, height], fill=current_end_color_pil)
        else: # Default to horizontal or add more directions (diagonal, radial etc.)
            wipe_position = int(progress * width)
            current_start_color_pil = tuple(start_color.astype(np.uint8))
            current_end_color_pil = tuple(end_color.astype(np.uint8))
            draw.rectangle([0, 0, wipe_position, height], fill=current_start_color_pil)
            draw.rectangle([wipe_position, 0, width, height], fill=current_end_color_pil)
            
        frames.append(img)
    return frames