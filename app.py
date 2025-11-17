from flask import Flask, request, jsonify, render_template
from transformers import pipeline
import pdfplumber
import os, re, time
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load summarization models (only once)
print("🔹 Loading summarization models...")
short_model = pipeline("summarization", model="facebook/bart-large-cnn")
long_model = pipeline("summarization", model="pszemraj/long-t5-tglobal-base-16384-book-summary")
print("✅ Models loaded successfully.")


def clean_text(text):
    text = re.sub(r'\r', ' ', text)
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def extract_text_from_pdf(path):
    text_parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def summarize_text(text):
    text = clean_text(text)
    word_count = len(text.split())

    if word_count < 250:
        result = short_model(text, max_new_tokens=200, min_length=30, do_sample=False)
        return result[0]['summary_text'].strip()

    chunks = [text[i:i + 3000] for i in range(0, len(text), 3000)]
    partial_summaries = []

    for chunk in chunks:
        part = long_model(chunk, max_new_tokens=300, min_length=50, do_sample=False)
        partial_summaries.append(part[0]['summary_text'].strip())

    final_input = " ".join(partial_summaries)
    final = short_model(final_input, max_new_tokens=250, min_length=50, do_sample=False)
    return final[0]['summary_text'].strip()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/summarize', methods=['POST'])
def summarize_plain_text():
    data = request.get_json()
    if not data or not data.get("text"):
        return jsonify({"error": "No text provided"}), 400

    text = data["text"]
    start = time.time()
    summary = summarize_text(text)
    elapsed = round(time.time() - start, 2)
    return jsonify({"summary": summary, "meta": {"time_seconds": elapsed}})


@app.route('/upload_pdf', methods=['POST'])
def upload_pdf():
    if 'file' not in request.files:
        return jsonify({"error": "No file part in request"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    filename = secure_filename(file.filename)
    path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(path)

    print("📄 Uploaded:", filename)  # Debug info

    text = extract_text_from_pdf(path)
    if not text.strip():
        return jsonify({"error": "No readable text found in PDF"}), 400

    start = time.time()
    summary = summarize_text(text)
    elapsed = round(time.time() - start, 2)
    return jsonify({"summary": summary, "meta": {"time_seconds": elapsed}})


if __name__ == '__main__':
    app.run(debug=True)
