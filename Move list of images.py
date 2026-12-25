import os
import shutil
import openpyxl

# === CONFIGURATION ===
excel_file_path = r"C:\Users\ishwarya.s\Downloads\list of images to move.xlsx"
sheet_name = 'Sheet2'
image_column = 'A'
source_folder = r"C:\Users\ishwarya.s\Downloads\4-July images\Need to Import"
output_folder = r"C:\Users\ishwarya.s\Downloads\4-July images\Need to Check_in_STIBO_"

# === CREATE OUTPUT FOLDER IF NOT EXISTS ===
os.makedirs(output_folder, exist_ok=True)

# === LOAD EXCEL FILE ===
wb = openpyxl.load_workbook(excel_file_path)
ws = wb[sheet_name]

# === READ IMAGE NAMES CORRECTLY ===
image_names = [cell.value.strip() for cell in ws[image_column] if cell.value]

# === MOVE MATCHING IMAGES ===
moved_count = 0
for image_name in image_names:
    source_path = os.path.join(source_folder, image_name)
    dest_path = os.path.join(output_folder, image_name)

    if os.path.isfile(source_path):
        shutil.move(source_path, dest_path)
        moved_count += 1
        print(f"Moved: {image_name}")
    else:
        print(f"Not found: {image_name}")

print(f"\nTotal images moved: {moved_count}")
