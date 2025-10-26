from transformers import pipeline

# load summarization pipeline
summarizer = pipeline("summarization", model="facebook/bart-large-cnn")

def summarize_email(text):
    if len(text.split()) < 30:
        return text  # skip short messages
    summary = summarizer(text, max_length=60, min_length=20, do_sample=False)
    return summary[0]['summary_text']
