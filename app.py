
from flask import Flask, request, jsonify, render_template, send_file
import joblib, os, re, tempfile
from transformers import pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from fpdf import FPDF
import nltk

nltk.download('stopwords', quiet=True)

app = Flask(__name__)

MODEL_PATH = 'models/email_classifier.pkl'
VECT_PATH = 'models/vectorizer.pkl'

if not os.path.exists(MODEL_PATH) or not os.path.exists(VECT_PATH):
    raise FileNotFoundError("Model files not found. Run train_model.py first to create models/")

model = joblib.load(MODEL_PATH)
vectorizer = joblib.load(VECT_PATH)


summarizer = pipeline("summarization", model="facebook/bart-large-cnn")

def basic_clean(text):
    t = str(text).lower()
    t = re.sub(r'http\S+', '', t)
    t = re.sub(r'[^a-z\s]', ' ', t)
    return t

def extract_keywords(text, top_n=6):
    text_clean = basic_clean(text)
    sentences = [s.strip() for s in re.split(r'[.!?]\s*', text_clean) if s.strip()]
    if not sentences:
        return []
    tfidf = TfidfVectorizer(stop_words='english', ngram_range=(1,2), max_features=2000)
    try:
        X = tfidf.fit_transform(sentences)
    except ValueError:
        return []
    feature_names = tfidf.get_feature_names_out()
    scores = X.sum(axis=0).A1
    indices = scores.argsort()[::-1][:top_n]
    keywords = [feature_names[i] for i in indices if scores[i] > 0]
    return keywords

def highlight_keywords_in_html(body, keywords):
    safe = str(body)
    kws = sorted(set(keywords), key=lambda x: -len(x))
    def repl(match):
        return f"<span class='kw'>{match.group(0)}</span>"
    for kw in kws:
        if not kw.strip():
            continue
        pattern = re.compile(re.escape(kw), flags=re.IGNORECASE)
        safe = pattern.sub(repl, safe)
    safe = safe.replace('\n', '<br>')
    return safe

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    subject = data.get('subject', '')
    body = data.get('body', '')
    full_text = (subject + ' ' + body).strip()
    if not full_text:
        return jsonify({"error": "Please provide subject or body"}), 400

   
    X_vec = vectorizer.transform([full_text])
    label = str(model.predict(X_vec)[0])
    proba = model.predict_proba(X_vec)[0]
    confidence = float(max(proba))


    try:
        if len(body.split()) < 20:
            summary_text = (body.strip() or subject.strip())
        else:
            s = summarizer(body, max_length=120, min_length=30, do_sample=False)
            summary_text = s[0]['summary_text']
    except Exception:
        summary_text = (body[:300] + '...') if len(body) > 300 else body

   
    keywords = extract_keywords(full_text, top_n=8)
    highlighted = highlight_keywords_in_html(body if body else subject, keywords)

    return jsonify({
        "label": label,
        "confidence": confidence,
        "summary": summary_text,
        "keywords": keywords,
        "highlighted_body": highlighted
    })

@app.route('/download', methods=['POST'])
def download_pdf():
    data = request.get_json()
    subject = data.get('subject', '')
    body = data.get('body', '')
    label = data.get('label', '')
    confidence = data.get('confidence', 0)
    summary = data.get('summary', '')
    keywords = data.get('keywords', [])

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "Email Analysis Report", ln=True, align='C')
    pdf.ln(6)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(40, 8, "Subject:")
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, subject)
    pdf.ln(2)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(40, 8, "Predicted Label:")
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 8, f"{label} ({confidence*100:.1f}%)", ln=True)
    pdf.ln(4)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(40, 8, "Summary:")
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, summary)
    pdf.ln(4)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(40, 8, "Keywords:")
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, ", ".join(keywords) if keywords else "N/A")
    pdf.ln(6)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(40, 8, "Full Email:")
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, body)

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf.output(tmp.name)
    tmp.close()
    return send_file(tmp.name, as_attachment=True, download_name="email_analysis.pdf")

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
