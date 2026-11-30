import sys
import os
from PIL import Image, ImageOps

def generate_assets(source_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    img = Image.open(source_path).convert("RGBA")

    # Trim empty transparent outer edges so the icon fills the space properly
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)

    # Sizes for in-app UI (window icon, splash/header logo)
    png_sizes = [32, 64, 128, 256]
    for size in png_sizes:
        padded = ImageOps.pad(img, (size, size), method=Image.Resampling.LANCZOS, color=(0, 0, 0, 0))
        padded.save(os.path.join(out_dir, f"bragi-icon-{size}x{size}.png"), "PNG")

    # Multi-layer .ico for PyInstaller & Windows Explorer
    ico_master = ImageOps.pad(img, (256, 256), method=Image.Resampling.LANCZOS, color=(0, 0, 0, 0))
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    ico_master.save(os.path.join(out_dir, "bragi.ico"), format="ICO", sizes=ico_sizes)

    print(f"Created bragi.ico and {len(png_sizes)} PNGs in '{out_dir}'")

if __name__ == "__main__":
    generate_assets(sys.argv[1], sys.argv[2])
