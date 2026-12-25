import pandas as pd
import requests
import os

# Load the Excel file
df = pd.read_excel(r"C:\Users\ishwarya.s\Desktop\AI - PYTHON\Images\Downloading_URL_Images_.xlsx") # Replace with your actual file

# Create a folder to store the downloaded images
output_folder = r"C:\Users\ishwarya.s\Downloads\Edwin - Missing Images 7-15-2025"
os.makedirs(output_folder, exist_ok=True)

# Loop through each row and download
for index, row in df.iterrows():
    image_url = row['Image URL']
    image_name = row['Image Name']
    save_path = os.path.join(output_folder, image_name)

    try:
        response = requests.get(image_url, timeout=10)
        if response.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(response.content)
            print(f"Downloaded: {image_name}")
        else:
            print(f"Failed to download {image_name} - Status code {response.status_code}")
    except Exception as e:
        print(f"Error downloading {image_name}: {e}")
