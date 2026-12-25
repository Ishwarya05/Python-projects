import openai
import pandas as pd
from datetime import datetime
import time
from collections import OrderedDict

# ====== CONFIGURATION ======
openai.api_key = "Replace with your actual key"
INPUT_EXCEL_PATH = r"C:\Users\ishwarya.s\Desktop\Python_Scipt\F&B\F&B_Gen_by_PartType_with existing_F&B_Input_FIle(14-Aug).xlsx"
OUTPUT_EXCEL_PATH = r"C:\Users\ishwarya.s\Desktop\Python_Scipt\F&B\F&B_Gen_by_PartType_with existing_F&B_Output_File(14-Aug).xlsx"
INPUT_COLUMN = "Input"
FNB_COUNT = 5
MODEL = "gpt-4o-mini"
TEMP = 0.2
MAX_TOKENS = 250  # Enough for 5 lines × ~50 chars
MAX_INPUT_CHARS = 180  # Trims overly long product descriptions
SLEEP_BETWEEN_CALLS = 0.6  # To avoid rate limiting

# ====== SYSTEM PROMPT ======
SYSTEM_PROMPT = f"""
You generate {FNB_COUNT} concise Features & Benefits (F&B) for automobile parts.

RULES:
- Exactly {FNB_COUNT} lines, no bullets or numbering
- Must include all the input data along with the part type to generate the Features and Benefits
- Each line < 150 characters
- No pronouns (I, we, you, your, our, us)
- No brand names or generic claims like 'easy to install'
- Use US English; correct grammar; capitalize part types
- Use normal capitalization for product names
- Only keep official abbreviations (UV, DOT, SAE, OEM, OE) in uppercase
- Do not end with a period
- Sort lines by ascending character length
- Output lines only
"""

# ====== HELPER FUNCTIONS ======
def trim_text(s: str, max_chars: int) -> str:
    s = str(s).strip()
    if len(s) <= max_chars:
        return s
    cut = s[:max_chars]
    last_space = cut.rfind(' ')
    return (cut[:last_space] if last_space > 40 else cut).strip() + "…"

def generate_fnb(part_text):
    """Call the API with trimmed input and return F&B points plus token counts."""
    try:
        resp = openai.ChatCompletion.create(
            model=MODEL,
            temperature=TEMP,
            max_tokens=MAX_TOKENS,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f'Part: "{part_text}"'}
            ],
        )
        content = resp.choices[0].message.content
        lines = [ln.strip("-• ").strip() for ln in content.splitlines() if ln.strip()]
        lines = [ln.rstrip(".") for ln in lines]  # remove trailing periods
        lines = sorted(lines, key=len)[:FNB_COUNT]
        if len(lines) < FNB_COUNT:
            lines += [""] * (FNB_COUNT - len(lines))

        usage = resp.usage
        return lines, usage.prompt_tokens, usage.completion_tokens

    except Exception as e:
        return [f"Error: {e}"] + [""] * (FNB_COUNT - 1), 0, 0

# ====== MAIN SCRIPT ======
start_time = datetime.now()
print("Start Time:", start_time)

# Read input Excel
df = pd.read_excel(INPUT_EXCEL_PATH)
total_rows = len(df)

# Track tokens
total_prompt_tokens = 0
total_completion_tokens = 0

# Cache to avoid duplicate processing
cache = OrderedDict()
fnb_results = []

for idx, row in df.iterrows():
    part_input = str(row[INPUT_COLUMN]).strip()
    current_index = idx + 1
    remaining = total_rows - current_index
    print(f"Processing {current_index}/{total_rows} — Remaining: {remaining}")

    if not part_input:
        fnb_results.append([""] * FNB_COUNT)
        continue

    if part_input in cache:
        fnb_results.append(cache[part_input])
        continue

    trimmed_input = trim_text(part_input, MAX_INPUT_CHARS)
    fb_points, in_tokens, out_tokens = generate_fnb(trimmed_input)
    total_prompt_tokens += in_tokens
    total_completion_tokens += out_tokens

    cache[part_input] = fb_points
    fnb_results.append(fb_points)

    time.sleep(SLEEP_BETWEEN_CALLS)

# Create DataFrame for F&B points
fnb_df = pd.DataFrame(fnb_results, columns=[f"F&B-{i+1}" for i in range(FNB_COUNT)])

# Save combined result
output_df = pd.concat([df, fnb_df], axis=1)
output_df.to_excel(OUTPUT_EXCEL_PATH, index=False)

# Summary
print(f"\nOutput saved to: {OUTPUT_EXCEL_PATH}")
print(f"Total Prompt Tokens: {total_prompt_tokens}")
print(f"Total Completion Tokens: {total_completion_tokens}")
print(f"Total Tokens: {total_prompt_tokens + total_completion_tokens}")
print(f"End Time: {datetime.now()}")
print(f"Duration: {datetime.now() - start_time}")
