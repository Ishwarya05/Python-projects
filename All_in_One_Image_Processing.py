from PIL import Image, ImageOps
from datetime import datetime
import numpy as np
import os
import time

# ---------- Settings ----------
INPUT_FOLDER  = r"C:\Users\ishwarya.s\Downloads\Carlyle - 09-Sep-25"
OUTPUT_FOLDER = r"C:\Users\ishwarya.s\Downloads\Carlyle - 09-Sep-25 - OP"

PADDING = 20
WHITE_THRESHOLD = 245
SKIP_EXISTING = True

# Output extension behavior:
#   "preserve" -> keep source extension (normalized; .jpeg/.pjp/.pjpeg/.jfif -> .jpg)
#   "force"    -> always use FORCE_EXT (e.g., ".jpg", ".png", ".tif", ".webp", ".bmp")
OUTPUT_EXT_MODE = "force"     # "preserve" or "force"
FORCE_EXT = ".tif"               # used only when OUTPUT_EXT_MODE == "force"

# If True and output format supports alpha (PNG/WEBP/TIFF), keep transparency instead of flattening to white
KEEP_ALPHA_WHEN_POSSIBLE = False

ALLOWED_EXTS = {
    '.jpg', '.jpeg', '.pjp', '.pjpeg', '.jfif',
    '.png', '.tif', '.tiff', '.bmp', '.webp'
}
# Per-format save options
JPEG_OPTS = dict(format="JPEG", quality=95, subsampling=0, optimize=True)
PNG_OPTS  = dict(format="PNG", optimize=True)
TIFF_OPTS = dict(format="TIFF", compression="tiff_adobe_deflate")  # or "tiff_lzw"
WEBP_OPTS = dict(format="WEBP", quality=95, method=6)
BMP_OPTS  = dict(format="BMP")
# ------------------------------

def ensure_chq_prefix_once(name_no_ext: str, prefix="CHQ"): # Set Prifit Here
    return name_no_ext if name_no_ext.upper().startswith(prefix) else f"{prefix}{name_no_ext}"

def open_first_frame(path: str) -> Image.Image:
    img = Image.open(path)
    try:
        if getattr(img, "n_frames", 1) > 1:
            img.seek(0)
    except Exception:
        pass
    return img

def choose_output_ext_and_params(input_ext: str):
    ext = input_ext.lower()
    jpeg_like = {'.jpg', '.jpeg', '.pjp', '.pjpeg', '.jfif'}

    if OUTPUT_EXT_MODE == "force":
        out_ext = FORCE_EXT.lower()
    else:
        out_ext = ".jpg" if ext in jpeg_like else ext

    if out_ext in (".jpg", ".jpeg"):
        fmt, kwargs = "JPEG", JPEG_OPTS.copy()
    elif out_ext == ".png":
        fmt, kwargs = "PNG", PNG_OPTS.copy()
    elif out_ext in (".tif", ".tiff"):
        fmt, kwargs = "TIFF", TIFF_OPTS.copy()
    elif out_ext == ".webp":
        fmt, kwargs = "WEBP", WEBP_OPTS.copy()
    elif out_ext == ".bmp":
        fmt, kwargs = "BMP", BMP_OPTS.copy()
    else:
        # Unknown extension -> default to JPEG
        out_ext, fmt, kwargs = ".jpg", "JPEG", JPEG_OPTS.copy()

    return out_ext, fmt, kwargs

def convert_for_output(img: Image.Image, fmt: str, icc_profile: bytes | None):
    """Convert image to appropriate mode for target format, optionally preserving alpha."""
    img = ImageOps.exif_transpose(img)

    # Decide if we can/should keep alpha
    supports_alpha = fmt in ("PNG", "WEBP", "TIFF")
    keep_alpha = KEEP_ALPHA_WHEN_POSSIBLE and supports_alpha

    if keep_alpha:
        # Ensure RGBA if we want to keep alpha
        if img.mode not in ("RGBA", "LA"):
            img = img.convert("RGBA")
        elif img.mode == "LA":
            img = img.convert("RGBA")
        return img

    # Otherwise, standardize to RGB on white
    if img.mode in ("RGBA", "LA", "P") or ("transparency" in img.info):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")

    return img

def crop_and_add_white_padding(input_path, output_path, fmt, save_kwargs, padding=PADDING, threshold=WHITE_THRESHOLD):
    try:
        img = open_first_frame(input_path)
        icc = img.info.get("icc_profile")

        img = convert_for_output(img, fmt, icc)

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

        # If keeping alpha, create RGBA canvas; else RGB white canvas
        if KEEP_ALPHA_WHEN_POSSIBLE and fmt in ("PNG", "WEBP", "TIFF"):
            canvas = Image.new("RGBA", (new_w, new_h), (255, 255, 255, 0))  # transparent padding
        else:
            canvas = Image.new("RGB", (new_w, new_h), (255, 255, 255))      # white padding

        canvas.paste(cropped, ((new_w - cropped.width) // 2, (new_h - cropped.height) // 2))

        # Attach ICC where supported
        if icc and fmt in ("JPEG", "PNG", "TIFF", "WEBP"):
            save_kwargs = save_kwargs.copy()
            save_kwargs["icc_profile"] = icc

        canvas.save(output_path, **save_kwargs)
        print(f"✅ Processed: {os.path.basename(input_path)} -> {os.path.basename(output_path)}")

    except Exception as e:
        print(f"❌ Error: {os.path.basename(input_path)} - {e}")
        # Fallback to JPEG if target format failed (e.g., plugin missing)
        try:
            if not output_path.lower().endswith(".jpg"):
                fallback = os.path.splitext(output_path)[0] + ".jpg"
                Image.open(input_path)  # ensure readable; re-open if needed
                # Rebuild with JPEG settings
                # (Recompute to ensure correct mode)
                img = open_first_frame(input_path)
                icc = img.info.get("icc_profile")
                img = convert_for_output(img, "JPEG", icc)
                arr = np.array(img)
                mask = np.any(arr < threshold, axis=-1)
                coords = np.argwhere(mask)
                if coords.size != 0:
                    y0, x0 = coords.min(axis=0)
                    y1, x1 = coords.max(axis=0) + 1
                    cropped = Image.fromarray(arr[y0:y1, x0:x1])
                    new_w = cropped.width + 2 * padding
                    new_h = cropped.height + 2 * padding
                    canvas = Image.new("RGB", (new_w, new_h), (255, 255, 255))
                    canvas.paste(cropped, ((new_w - cropped.width) // 2, (new_h - cropped.height) // 2))
                    kwargs = JPEG_OPTS.copy()
                    if icc:
                        kwargs["icc_profile"] = icc
                    canvas.save(fallback, **kwargs)
                    print(f"⚠️  Saved as JPEG fallback: {os.path.basename(fallback)}")
        except Exception as e2:
            print(f"❌ Fallback failed: {os.path.basename(input_path)} - {e2}")

def should_process(filename: str) -> bool:
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTS

def main():
    start_time = datetime.now()
    print(f"Process started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    for filename in os.listdir(INPUT_FOLDER):
        if not should_process(filename):
            continue

        base_no_ext, ext = os.path.splitext(filename)
        out_base = ensure_chq_prefix_once(base_no_ext)

        out_ext, fmt, save_kwargs = choose_output_ext_and_params(ext)
        out_path = os.path.join(OUTPUT_FOLDER, out_base + out_ext)

        if SKIP_EXISTING and os.path.exists(out_path):
            print(f"⏭️  Skipped (exists): {os.path.basename(out_path)}")
            continue

        in_path = os.path.join(INPUT_FOLDER, filename)
        crop_and_add_white_padding(in_path, out_path, fmt, save_kwargs, padding=PADDING, threshold=WHITE_THRESHOLD)

    time.sleep(1)
    end_time = datetime.now()
    print(f"Process finished at: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total duration: {end_time - start_time}")

if __name__ == "__main__":
    main()
