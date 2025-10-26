# train_model.py
import pandas as pd
import re
import nltk
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import joblib
import os

nltk.download('stopwords', quiet=True)

def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'http\S+', '', text)
    text = re.sub(r'\d+', '', text)
    text = re.sub(r'[^\w\s]', '', text)
    return text

# Load dataset
df = pd.read_csv('emails.csv')  # columns: text,label
print("Columns detected:", df.columns)

text_col = 'text'
label_col = 'label'

df[text_col] = df[text_col].astype(str).apply(clean_text)

# Split
X_train, X_test, y_train, y_test = train_test_split(df[text_col], df[label_col],
                                                    test_size=0.2, random_state=42)

vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1,2), max_features=8000)
X_train_vec = vectorizer.fit_transform(X_train)
X_test_vec = vectorizer.transform(X_test)

model = LogisticRegression(max_iter=1000)
model.fit(X_train_vec, y_train)

accuracy = model.score(X_test_vec, y_test)
print(f"✅ Model Accuracy: {accuracy:.2f}")

os.makedirs('models', exist_ok=True)
joblib.dump(model, 'models/email_classifier.pkl')
joblib.dump(vectorizer, 'models/vectorizer.pkl')
print("✅ Saved model and vectorizer to models/")
