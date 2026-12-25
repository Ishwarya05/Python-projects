from PIL import Image
from datetime import datetime
import numpy as np
import os
import time

# === USER INPUT ===
input_folder = r"C:\Users\ishwarya.s\Downloads\OneDrive_1_8-1-2025"
output_folder = r"C:\Users\ishwarya.s\Downloads\Carlyle_01-Aug Images_OP"
desired_extension = "tif"   # 'jpg', 'png', or 'tif'
prefix = "CHQ"
padding = 80

# === SETUP ===
os.makedirs(output_folder, exist_ok=True)
start_time = datetime.now()
print(f"📌 Process started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")

def crop_and_add_white_padding(input_path, output_path, padding):
    try:
        img_pil = Image.open(input_path)

        if img_pil.mode in ("RGBA", "LA") or ("transparency" in img_pil.info):
            bg = Image.new("RGB", img_pil.size, (255, 255, 255))
            bg.paste(img_pil, mask=img_pil.convert("RGBA").split()[-1])
            img_pil = bg
        else:
            img_pil = img_pil.convert("RGB")

        img_np = np.array(img_pil)
        mask = np.any(img_np < 245, axis=-1)
        coords = np.argwhere(mask)

        if coords.size == 0:
            print(f"⚪ Skipped (fully white): {os.path.basename(input_path)}")
            return

        y0, x0 = coords.min(axis=0)
        y1, x1 = coords.max(axis=0) + 1

        cropped_np = img_np[y0:y1, x0:x1]
        cropped_pil = Image.fromarray(cropped_np)

        new_width = cropped_pil.width + 2 * padding
        new_height = cropped_pil.height + 2 * padding
        white_bg = Image.new("RGB", (new_width, new_height), (255, 255, 255))
        white_bg.paste(cropped_pil, (padding, padding))

        save_format = 'JPEG' if desired_extension.lower() == 'jpg' else desired_extension.upper()
        if save_format == 'TIF':
            save_format = 'TIFF'

        white_bg.save(output_path, format=save_format)
        print(f"✅ Processed: {os.path.basename(output_path)}")

    except Exception as e:
        print(f"❌ Error processing {os.path.basename(input_path)}: {e}")

# === PROCESS IMAGES ===
for filename in os.listdir(input_folder):
    name_lower = filename.lower()
    if not name_lower.endswith(('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.gif')):
        continue

    base_name, ext = os.path.splitext(filename)

    if base_name.startswith(prefix):
        print(f"⏭️ Skipped (prefix exists): {filename}")
        continue

    if ext.lstrip('.').lower() == desired_extension.lower():
        print(f"⏭️ Skipped (already {desired_extension}): {filename}")
        continue

    input_path = os.path.join(input_folder, filename)
    new_filename = f"{prefix}{base_name}.{desired_extension}"
    output_path = os.path.join(output_folder, new_filename)

    crop_and_add_white_padding(input_path, output_path, padding)
    time.sleep(0.2)  # Optional: pause between files

# === FINISH ===
end_time = datetime.now()
print(f"\n✅ Process finished at: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"🕒 Total duration: {end_time - start_time}")
