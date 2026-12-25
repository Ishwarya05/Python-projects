import openai
import openpyxl as op
import pandas as pd
import re
output_excel_file_path=r"C:\Users\ishwarya.s\Downloads\EC- ODN Files\Meritor_09-July - Output.xlsx"
input_excel_data=op.load_workbook(r"C:\Users\ishwarya.s\Downloads\EC- ODN Files\Meritor_09-July.xlsx")
input1=(input_excel_data["Sheet1"])["A"]
input2=(input_excel_data["Sheet1"])["B"]
openai.api_key ="Enter your API key"
master_list=[]
no_of_records=1335
input_messages =[
  {
    "role": "system",
    "content": """
You are a helpful assistant that generates concise, standardized automotive part titles based on the following format:

Format: brand + Part Type + Attribute

Instructions:
- Use the brand name provided (e.g., Meritor,ZF WABCO,Fras-Le, Mach, AxleTech).
- Exclude vehicle applications like model numbers (e.g., KW T680, PB 389, etc.).
- Include only one relevant specifications such as size, Length, Diameter, Thread size, shape, light type, lumen count, or other notable features.
- Do not repeat or rephrase style or category names unnecessarily.
- Re
- Only return the final product title. Do not include extra descriptions or explanations.
- Don't include the part number in the output title.


### Example Inputs and Outputs:

Input:
Title: Title:21 Watts LED Lighting Load Resistor - Male Bullet Plug to Male Bullet Plug Connector_Style:Adapter

Output:
Truxx LED Lighting Load Resistor 21 Watts Male Bullet Plug Connector

---

Input:
Title: Euclid Left Hand Wheel Stud 3 3/8" Long Headed 0.75" Thread Diameter  Serration 1.25" Head Diameter

Output:
Euclid Wheel Stud 3/8" Long Left Hand

---

Input:
Title: Euclid Brake Hardware Kit ES-II Shoes 16.5" Brake Diameter_ Title : AIR BRAKE MINOR BRAKE REPAIR KIT

Output:
Euclid Air Brake Minor Repair Kit 16.5" Diameter

---

Input:
Title: Brand: Euclid_ Marketing Group: Threaded Rod_ Title : SUSPENSION - THREADED ROD_ Length: 44.00 in._ Thread Size: 0.625 in._ Thread Length: 6.00 in.

Output:
Euclid Suspension Threaded Rod 44" Length

---

Input:
Title: PB. / KW. 11.5" Low Roof Day Cab Sun Visor_Style:Sun Visor_Material:Stainless Steel_What's Included:1 x Sun Visor, Hardware, Trux Brackets

Output:
Truxx Sun Visor 11.5" Low Roof Day Cab Stainless Steel

---

Input:
Title: 4.5" x 2" Mini Bezel-Less LED Work Lamps with Modern Design & High Power Performance - Spot Beam | 2200 Lumens_Style:Mini, Rectangular_What's Included:Mounting Bracket & Hardware_Lens Material:Polycarbonate_Waterproof Rating:IP67 Rating_Diodes:2 Diodes_Lens Color:Clear_LED Color:White_Operating Voltage:10-30 Volts_Beam Pattern:Spot Beam

Output:
Truxx LED Work Lamps Mini Bezel-Less 4.5" x 2" Spot Beam 2200 Lumens

---

Input:
Title: Amber/Red Turn & Marker to Green Auxiliary Square Reflector Double Face LED Light - Double Post | 38 Diodes | Clear Lens_Style:Double Face, Fender_What's Included:4 Electrical Wires_Lens Material:Polycarbonate_Waterproof Rating:IP67 Rating_Diodes:38 Diodes_Lens Color:Clear_LED Color:Amber/Red/Green_Operating Voltage:12 Volts

Output:
Truxx LED Light Double Face 38 Diodes Clear Lens

---

Input:
Title:WS. 5700 XE Double Licence Plate Holder (All Years) - High Mount_Style:Licence Plate_Material:Stainless Steel_What's Included:License Plate Bezel & Hardware
Output:
Truxx Licence Plate Holder Double High Mount Stainless Steel

---

Input:
Title:Title:WS. 4900 EX/FA/SA Bug Deflector Hood Shield (1993-2011)_Style:Bug Deflector_Material:Stainless Steel_What's Included:1 x Bug Deflector, Hardware
Output:
Truxx Bug Deflector Hood Shield Stainless Steel

---

Input:
Title:Title:Title:Volvo VN/VNL LED Projector Headlight Assembly with LED Glow Position, Turn & Marker Accents - Black (Driver Side)_Style:Volvo_Lens Material:Polycarbonate_Waterproof Rating:IP56 Rating_Diodes:Marker & DRL: 18 Diodes, Turn_Lens Color:Clear_Operating Voltage:12 Volts_Housing Material:Polypropylene_Current Draw @ $12 Volts:High: 3 Amps, Low: 1.5 Amps_Raw Lumens:High: 2770 Lumens, Low: 1590 Lumens_Effective Lumens:High: 1500 Lumens, Low: 1000 Lumens_LED Power:High: 36 Watts, Low: 18 Watts_Bulb Type:LED Projector_DRL Amperage (Watts/Amps):0.6 Watts_Interior Color:Black_Gauge:18 AWG
Output:
Truxx Headlight Assembly LED Projector Black Housing Clear Lens

---

Input:
Title:Brand:Grote_Title:Compact LED Beacons_Part Title:79250Magnet Mount, Class I, Amber with Clear Lens_Gauge:18 GA
Output:
Grote LED Beacons Compact Magnet Mount Class I Amber Clear Lens 18 GA
"""
  }
]

num=0
input_token=0
output_token=0
for in1,in2 in zip(input1,input2):
    try:
        messages=input_messages.copy()
        message=in2.value
        if message!=None:
            messages.append({"role":"user","content":message})
            chat=openai.ChatCompletion.create(model="gpt-3.5-turbo-0125",messages=messages)
            num+=1
            input_token+=int(chat.usage.prompt_tokens)
            output_token+=int(chat.usage.completion_tokens)
        else:
            continue
        reply = chat.choices[0].message.content.strip()
        if len(reply) > 80:
            reply = reply[:80].rstrip()

        master_list.append({"part number":str(in1.value),"input":message,"output":reply})
        # print(reply,"---")
        print("*"*20,"input_tokens=",input_token,", output_tokens=",output_token,", percentage of completion=",(num*100)/no_of_records,"*"*20)
    except Exception as e:
        print(e)
        master_list.append({"ID":str(in1.value)})
df=pd.DataFrame(master_list)
df.to_excel(output_excel_file_path, index=False)
