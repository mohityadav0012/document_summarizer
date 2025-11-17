import requests

url = "http://127.0.0.1:5000/upload_pdf"

file_path = "sample.pdf"   # replace with your PDF file

with open(file_path, "rb") as f:
    response = requests.post(url, files={"file": f})

print("Status:", response.status_code)
print(response.json())
