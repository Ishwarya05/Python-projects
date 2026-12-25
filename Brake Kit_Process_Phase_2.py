import pandas as pd
from openpyxl import load_workbook
import io

# ====== FILE PATHS ======
input_file  = r"C:\Users\ishwarya.s\Downloads\Input 1\Output\final_output_enhanced.xlsx"
output_file = r"C:\Users\ishwarya.s\Downloads\Input 1\Output\Final_phase_2.xlsx"

# ====== SETTINGS ======
sheet_to_process    = ["Matched Data"]
recommended_sheet   = "Recommended Kits"
remove_codes        = {"400058656", "199236508", "3716879"}
group_columns       = ["Make", "Year", "Model", "Engine", "Kit Number"]

# ================================================
# STEP 1 — Remove unwanted codes (openpyxl)
# ================================================
def clean_row(code_string, name_string):
    if not code_string:
        return "", ""

    codes = [c.strip() for c in str(code_string).split(";")]

    name_string = str(name_string).replace("@", "")
    if ";" in name_string:
        names = [n.strip() for n in name_string.split(";")]
        sep = ";"
    else:
        names = [n.strip() for n in name_string.split(",")]
        sep = ", "

    cleaned_codes = []
    cleaned_names = []

    for i, code in enumerate(codes):
        if code not in remove_codes:
            cleaned_codes.append(code)
            if i < len(names):
                cleaned_names.append(names[i])

    return ";".join(cleaned_codes), sep.join(cleaned_names)

wb = load_workbook(input_file)

for sheet_name in sheet_to_process:
    if sheet_name in wb.sheetnames:
        ws = wb[sheet_name]

        headers = {}
        for col in range(1, ws.max_column + 1):
            header_value = ws.cell(row=1, column=col).value
            headers[header_value] = col

        code_col = headers.get("CommentCode")
        name_col = headers.get("Added for CommentCode")

        if code_col and name_col:
            for row in range(2, ws.max_row + 1):
                code_value = ws.cell(row=row, column=code_col).value
                name_value = ws.cell(row=row, column=name_col).value

                new_code, new_name = clean_row(code_value, name_value)

                ws.cell(row=row, column=code_col).value = new_code
                ws.cell(row=row, column=name_col).value = new_name

# Save to buffer
buffer = io.BytesIO()
wb.save(buffer)
buffer.seek(0)

print("Step 1 Done — Codes removed ✅")

# ================================================
# STEP 2 — Merge CommentCodes (pandas)
# ================================================
def clean_codes(series):
    codes = []
    for value in series:
        if value.strip() != "":
            for code in value.split(";"):
                clean_code = code.strip()
                if clean_code:
                    codes.append(clean_code)
    unique_codes = list(dict.fromkeys(codes))
    return ";".join(unique_codes)

df = pd.read_excel(buffer, sheet_name=sheet_to_process[0], dtype=str)
df = df.fillna("")

# Check group columns exist
missing = [col for col in group_columns if col not in df.columns]
if missing:
    print(f"\n❌ Missing group columns: {missing}")
    print("Actual columns:", list(df.columns))
    exit()

# Merge duplicate CommentCodes per group
df["CommentCode"] = (
    df.groupby(group_columns)["CommentCode"]
    .transform(clean_codes)
)

# Drop the "Added for CommentCode" column
if "Added for CommentCode" in df.columns:
    df = df.drop(columns=["Added for CommentCode"])

print("Step 2 Done — CommentCodes merged & column dropped ✅")

# ================================================
# STEP 3 — Lookup from Recommended Kits sheet
# ================================================

# Re-read the Recommended Kits sheet from original workbook
buffer.seek(0)
df_lookup = pd.read_excel(buffer, sheet_name=recommended_sheet, dtype=str)
df_lookup = df_lookup.fillna("")

# ====== Strip ALL column names first ======
df_lookup.columns = df_lookup.columns.str.strip()

# ====== Debug: print actual column names ======
print("\nRecommended Kits columns:")
for col in df_lookup.columns:
    print(f"  >>> '{col}'")

# ====== Now strip values in the key columns ======
df_lookup["Review Kit #"]           = df_lookup["Review Kit #"].str.strip()
df_lookup["Actual Kit Number"]      = df_lookup["Actual Kit Number"].str.strip()
df_lookup["Brake Kit MPCC #"]       = df_lookup["Brake Kit MPCC #"].str.strip()
df_lookup["Brake Kit Comment Code"] = df_lookup["Brake Kit Comment Code"].str.strip()

# Build lookup dictionary: Review Kit # → (Actual Kit Number, Brake Kit MPCC #)
lookup_dict = dict(
    zip(
        df_lookup["Review Kit #"],
        zip(
            df_lookup["Actual Kit Number"],
            df_lookup["Brake Kit MPCC #"],
            df_lookup["Brake Kit Comment Code"]
        )
    )
)

# Strip Kit Number in result df before lookup
df["Kit Number"] = df["Kit Number"].str.strip()

# Map values
df["Actual Kit Number"]      = df["Kit Number"].map(lambda x: lookup_dict.get(x, ("", "", ""))[0])
df["Brake Kit MPCC #"]       = df["Kit Number"].map(lambda x: lookup_dict.get(x, ("", "", ""))[1])
df["Brake Kit Comment Code"] = df["Kit Number"].map(lambda x: lookup_dict.get(x, ("", "", ""))[2])

# ====== Merge CommentCode + Brake Kit Comment Code ======
def merge_comment_codes(row):
    code1 = str(row["CommentCode"]).strip()
    code2 = str(row["Brake Kit Comment Code"]).strip()

    if code1 and code2:
        return code1 + ";" + code2
    elif code1:
        return code1
    elif code2:
        return code2
    else:
        return ""

# Place merged result in "Code" column (create if not present)
df["Code"] = df.apply(merge_comment_codes, axis=1)

# ====== Keep only required columns in final output ======
final_columns = ["Make", "Year", "Model", "Engine", "Kit Number", 
                 "Actual Kit Number", "Brake Kit MPCC #", "Code"]

# Check which ones are missing (for debug)
missing_final = [col for col in final_columns if col not in df.columns]
if missing_final:
    print(f"⚠️ These columns were not found and will be skipped: {missing_final}")

# Keep only available columns from the final list
df = df[[col for col in final_columns if col in df.columns]]

print("Columns filtered — only required columns retained ✅")

print("Step 3 Done — Actual Kit Number, Brake Kit MPCC # mapped & CommentCodes merged ✅")


# ================================================
# STEP 4 — Save final output
# ================================================

# Keep only required columns
final_columns = ["Make", "Year", "Model", "Engine", "Kit Number",
                 "Actual Kit Number", "Brake Kit MPCC #", "Code"]
df = df[[col for col in final_columns if col in df.columns]]

# Deduplicate
df = df.drop_duplicates(subset=["Make", "Year", "Model", "Engine", "Kit Number",
                                 "Actual Kit Number", "Brake Kit MPCC #", "Code"]).reset_index(drop=True)

print(f"Duplicates removed — {len(df)} unique rows retained ✅")

# Save
df.to_excel(output_file, index=False)
print("All Done! Output saved to:", output_file)
