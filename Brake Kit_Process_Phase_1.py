import pandas as pd
import openpyxl as op
from tqdm import tqdm
from pathlib import Path

# ─────────────────────────────────────────
# FILE PATHS  –  adjust as needed
# ─────────────────────────────────────────
pad_file         = r"C:\Users\ishwarya.s\Downloads\XMY_20260721\Test\Input\pad.xlsx"
rotor_file       = r"C:\Users\ishwarya.s\Downloads\XMY_20260721\Test\Input\rotor.xlsx"
input_file       = r"C:\Users\ishwarya.s\Downloads\XMY_20260721\Test\Input\input data.xlsx"
commentcode_file = r"C:\Users\ishwarya.s\Downloads\XMY_20260721\Test\Input\Comment.xlsx"
output_file      = r"C:\Users\ishwarya.s\Downloads\XMY_20260721\Test\Input\Phase_1_file.xlsx"

# Auto-create output folder if missing
Path(output_file).parent.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────
# STEP 1 – Load source files
# ─────────────────────────────────────────
print("\n📂  Loading source files...")

with tqdm(total=4, desc="Reading files", unit="file", ncols=70) as pbar:
    df_pad       = pd.read_excel(pad_file,         dtype=str); pbar.update(1)
    df_rotor     = pd.read_excel(rotor_file,        dtype=str); pbar.update(1)
    wb           = op.load_workbook(input_file);                pbar.update(1)
    df_cc_master = pd.read_excel(commentcode_file, dtype=str); pbar.update(1)

# ─────────────────────────────────────────
# STEP 2 – Build CommentCode lookup dict
# ─────────────────────────────────────────
df_cc_master.columns = df_cc_master.columns.str.strip()
code_dict = dict(zip(
    df_cc_master["CommentCode"].str.strip(),
    df_cc_master["CommentCodename"].str.strip()
))

def map_comment_codes(code_string):
    if pd.isna(code_string) or str(code_string).strip() in ("", "nan"):
        return ""
    codes   = str(code_string).split(";")
    results = [code_dict[c.strip()] for c in codes if c.strip() in code_dict]
    return "; ".join(results)

# ─────────────────────────────────────────
# STEP 3 – Clean key columns
# ─────────────────────────────────────────
def clean_column(df, col):
    df[col] = df[col].astype(str).str.replace(".0", "", regex=False).str.strip()

for df, col in [(df_pad,   "VendorItemNumber"), (df_pad,   "Reference"),
                (df_rotor, "VendorItemNumber"), (df_rotor, "Reference")]:
    clean_column(df, col)

# ─────────────────────────────────────────
# STEP 4 – Match pad + rotor, then stack
# ─────────────────────────────────────────
sheet    = wb["Sheet1"]
all_rows = [r for r in sheet.iter_rows(min_row=1, values_only=True) if r[0] is not None]

master_list    = []
unmatched_list = []

shared_cols = [
    "Make", "Year", "Model", "Engine", "ItemType",
    "Position", "VendorCode", "VendorItemNumber",
    "UpdateType", "CommentCode", "PerCarQty", "Kit Number"  # ← updated
]

print(f"\n🔍  Processing {len(all_rows)} input rows...\n")

with tqdm(total=len(all_rows), desc="Processing", unit="row", ncols=70,
          bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{percentage:3.0f}%] {elapsed}<{remaining}") as pbar:

    for row in all_rows:
        pad_item, rotor_item, kit_no = row
        pad_item   = str(pad_item).strip()
        rotor_item = str(rotor_item).strip()
        kit_no     = str(kit_no).strip()

        filtered_pad   = df_pad[df_pad["VendorItemNumber"] == pad_item]
        filtered_rotor = df_rotor[df_rotor["VendorItemNumber"] == rotor_item]

        pad_found   = not filtered_pad.empty
        rotor_found = not filtered_rotor.empty

        # ── Determine reason if not matched ──────────────────────────
        if not pad_found and not rotor_found:
            reason = "Pad Part Number Not Found & Rotor Part Number Not Found"
        elif not pad_found:
            reason = "Pad Part Number Not Found"
        elif not rotor_found:
            reason = "Rotor Part Number Not Found"
        else:
            fp = filtered_pad.assign(**{"Kit Number": kit_no})    # ← updated
            fr = filtered_rotor.assign(**{"Kit Number": kit_no})  # ← updated
            matched = pd.merge(fp, fr, on="Reference", how="inner", suffixes=("_x", "_y"))

            if matched.empty:
                reason = "Reference Not Matched"
            else:
                reason = None

        if reason:
            unmatched_list.append({
                "Pad_VendorItemNumber":   pad_item,
                "Rotor_VendorItemNumber": rotor_item,
                "Kit Number":             kit_no,   # ← updated
                "Reason":                 reason
            })
            pbar.update(1)
            continue

        # ── Process matched rows ──────────────────────────────────────
        matched.columns = matched.columns.str.strip()

        x_cols = [c + "_x" for c in shared_cols]
        y_cols = [c + "_y" for c in shared_cols]

        df_x = matched[x_cols].copy()
        df_x.columns = shared_cols

        df_y = matched[y_cols].copy()
        df_y.columns = shared_cols

        stacked = pd.concat([df_x, df_y], ignore_index=True)
        master_list.append(stacked)

        pbar.update(1)

# ─────────────────────────────────────────
# STEP 5 – Apply CommentCode mapping
# ─────────────────────────────────────────
print(f"\n🔖  Mapping CommentCode descriptions...")

if master_list:
    final_df = pd.concat(master_list, ignore_index=True)

    final_df["Added for CommentCode"] = final_df["CommentCode"].apply(map_comment_codes)

    # Place "Added for CommentCode" right after "CommentCode"
    cc_idx = final_df.columns.get_loc("PerCarQty")
    cols   = list(final_df.columns)
    cols.remove("Added for CommentCode")
    cols.insert(cc_idx + 1, "Added for CommentCode")
    final_df = final_df[cols]
else:
    final_df = pd.DataFrame(columns=shared_cols + ["Added for CommentCode"])

# ─────────────────────────────────────────
# STEP 6 – Write output (2 sheets)
# ─────────────────────────────────────────
print(f"\n💾  Writing output file...")

with tqdm(total=1, desc="Saving file", unit="file", ncols=70) as pbar:
    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

        # Sheet 1 – Matched data
        final_df.to_excel(writer, sheet_name="Matched Data", index=False)

        # Sheet 2 – Not matched data with reason
        if unmatched_list:
            unmatched_df = pd.DataFrame(unmatched_list)
        else:
            unmatched_df = pd.DataFrame(columns=["Pad_VendorItemNumber", "Rotor_VendorItemNumber", "Kit Number", "Reason"])  # ← updated
        unmatched_df.to_excel(writer, sheet_name="Not Matched", index=False)

    pbar.update(1)

print(f"\n🎉  Done! File saved to:\n    {output_file}")
print(f"    ✅  Matched rows   : {len(final_df)}")
print(f"    ❌  Unmatched rows : {len(unmatched_list)}\n")