import os
import pandas as pd

# === CONFIGURATION ===
excel_file_path = r"C:\Users\ishwarya.s\Downloads\Rename.xlsx" # Path to your Excel file
sheet_name = "Sheet1"                                 # Excel sheet name
source_folder = r"C:\Users\ishwarya.s\Downloads\exported_images_tiff"      # Folder containing the images

# === LOAD EXCEL FILE ===
df = pd.read_excel(excel_file_path, sheet_name=sheet_name)

# Ensure columns are correctly named
df.columns = df.columns.str.strip()
if 'Old Name' not in df.columns or 'New Name' not in df.columns:
    raise ValueError("Excel must have 'Old Name' and 'New Name' columns")

# === RENAME IMAGES ===
for index, row in df.iterrows():
    old_name = row['Old Name']
    new_name = row['New Name']

    old_path = os.path.join(source_folder, old_name)
    new_path = os.path.join(source_folder, new_name)

    if os.path.exists(old_path):
        os.rename(old_path, new_path)
        print(f"Renamed: {old_name} ➜ {new_name}")
    else:
        print(f"File not found: {old_name}")

print("✅ Renaming complete.")
