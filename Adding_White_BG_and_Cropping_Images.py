from PIL import Image, ImageOps
from datetime import datetime
import numpy as np
import os
import time

# ---------- Settings ----------
INPUT_FOLDER  = r"C:\Users\ishwarya.s\Downloads\car-10"
OUTPUT_FOLDER = r"C:\Users\ishwarya.s\Downloads\car-10 - OP"

PADDING = 20
WHITE_THRESHOLD = 245
SKIP_EXISTING = True

ALLOWED_EXTS = {
    '.jpg', '.jpeg', '.pjp', '.pjpeg', '.jfif',
    '.png', '.tif', '.tiff', '.bmp', '.webp'
}
# ------------------------------

def open_first_frame(path: str) -> Image.Image:
    img = Image.open(path)
    try:
        if getattr(img, "n_frames", 1) > 1:
            img.seek(0)
    except Exception:
        pass
    return img

def crop_and_add_white_padding(input_path, output_path, padding=PADDING, threshold=WHITE_THRESHOLD):
    try:
        img = open_first_frame(input_path)
        img = ImageOps.exif_transpose(img)

        # Convert to RGB with white background if transparency exists
        if img.mode in ("RGBA", "LA", "P") or ("transparency" in img.info):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[-1])
            img = bg
        elif img.mode != "RGB":
            img = img.convert("RGB")

        arr = np.array(img)
        mask = np.any(arr < threshold, axis=-1)
        coords = np.argwhere(mask)
        if coords.size == 0:
            print(f"Skipped (all white): {os.path.basename(input_path)}")
            return

        y0, x0 = coords.min(axis=0)
        y1, x1 = coords.max(axis=0) + 1
        cropped = Image.fromarray(arr[y0:y1, x0:x1])

        new_w = cropped.width + 2 * padding
        new_h = cropped.height + 2 * padding
        canvas = Image.new("RGB", (new_w, new_h), (255, 255, 255))
        canvas.paste(cropped, ((new_w - cropped.width) // 2, (new_h - cropped.height) // 2))

        canvas.save(output_path)
        print(f"✅ Cropped: {os.path.basename(output_path)}")

    except Exception as e:
        print(f"❌ Error: {os.path.basename(input_path)} - {e}")

def should_process(filename: str) -> bool:
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTS

def main():
    start_time = datetime.now()
    print(f"Process started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    for filename in os.listdir(INPUT_FOLDER):
        if not should_process(filename):
            continue

        in_path = os.path.join(INPUT_FOLDER, filename)
        out_path = os.path.join(OUTPUT_FOLDER, filename)

        if SKIP_EXISTING and os.path.exists(out_path):
            print(f"⏭️  Skipped (exists): {filename}")
            continue

        crop_and_add_white_padding(in_path, out_path, padding=PADDING, threshold=WHITE_THRESHOLD)

    time.sleep(1)
    end_time = datetime.now()
    print(f"Process finished at: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total duration: {end_time - start_time}")

if __name__ == "__main__":
    main()
