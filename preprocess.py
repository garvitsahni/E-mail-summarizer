import re
import nltk
from nltk.corpus import stopwords

nltk.download('stopwords')
stop_words = set(stopwords.words('english'))

def clean_text(text):
    text = re.sub(r'<[^>]+>', '', text)        # remove HTML tags
    text = re.sub(r'http\S+', '', text)        # remove links
    text = re.sub(r'[^a-zA-Z\s]', '', text)    # keep only letters
    text = text.lower()
    text = ' '.join([word for word in text.split() if word not in stop_words])
    return text
