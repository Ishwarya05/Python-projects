import openai
import openpyxl as op
import pandas as pd
import re
output_excel_file_path=r"C:\Users\ishwarya.s\Downloads\Trux - Manual_Output.xlsx"
input_excel_data=op.load_workbook(r"C:\Users\ishwarya.s\Downloads\Trux - Manual.xlsx")
input1=(input_excel_data["Sheet1"])["A"]
input2=(input_excel_data["Sheet1"])["B"]
openai.api_key ="API Key"
master_list=[]
no_of_records=1335
input_messages =[
  {
    "role": "system",
  "content": """
You are a helpful assistant that reformats automotive product titles into a standardized ODN structure.

**ODN Format:**  
Brand + Sub Brand (if available) + Part Type + Attribute 1 (optional) + Attribute 2 (optional) + Attribute 3 (optional)

**Instructions:**
- Extract the **Brand** from the input (e.g., Trux, Grote, Euclid)
- Include the **Sub Brand** only if it is clearly mentioned
- Identify the **Part Type** from the core of the product title (e.g., Sleeper Panel, LED Light, Mirror Arm)
- Choose up to **three meaningful attributes**, such as:
  - Size (e.g., 48")
  - Style (e.g., Blank)
  - Mounting or compatibility (e.g., for Extender → Extender Compatible)
- Do **not** include marketing words or filler phrases
- Do **not** include vehicle models or part numbers
- Do **not** end the title with a raw numeric value — always include a unit or descriptor (e.g., 48" → 48" Length)
- Return only the final product title following the ODN format
- Do not include any explanations, punctuation, or extra text

---

**Example Input:**  
Trux 48" Blank Sleeper Panel for Extender

**Example Output:**  
Trux Sleeper Panel Blank 48" Extender Compatible

"""
  }
]

num = 0
input_token = 0
output_token = 0

for in1, in2 in zip(input1, input2):
    try:
        messages = input_messages.copy()
        message = in2.value
        if message is not None:
            messages.append({"role": "user", "content": message})
            chat = openai.ChatCompletion.create(model="gpt-3.5-turbo-0125", messages=messages)
            num += 1
            input_token += int(chat.usage.prompt_tokens)
            output_token += int(chat.usage.completion_tokens)
        else:
            continue

        reply = chat.choices[0].message.content.strip()

        master_list.append({
            "part number": str(in1.value),
            "input": message,
            "output": reply
        })

        print("*" * 20, f"input_tokens={input_token}, output_tokens={output_token}, percentage of completion={(num * 100) / no_of_records:.2f}%", "*" * 20)

    except Exception as e:
        print(e)
        master_list.append({"part number": str(in1.value), "input": message, "output": "Error: " + str(e)})

df = pd.DataFrame(master_list)
df.to_excel(output_excel_file_path, index=False)
