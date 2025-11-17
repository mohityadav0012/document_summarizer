import requests

url = "http://127.0.0.1:5000/summarize"

payload = {
    "text": "This is a simple test for the summarizer API."
}

response = requests.post(url, json=payload)
print("Status:", response.status_code)
print(response.json())
