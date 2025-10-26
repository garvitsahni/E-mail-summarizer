// static/script.js
const analyzeBtn = document.getElementById('analyzeBtn');
const downloadBtn = document.getElementById('downloadBtn');
const clearBtn = document.getElementById('clearBtn');

async function analyzeEmail() {
  const subject = document.getElementById('subject').value;
  const body = document.getElementById('body').value;
  if (!subject && !body) return alert('Please enter subject or body.');

  analyzeBtn.disabled = true;
  analyzeBtn.textContent = 'Analyzing...';

  const res = await fetch('/analyze', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({subject, body})
  });
  const data = await res.json();
  analyzeBtn.disabled = false;
  analyzeBtn.textContent = 'Analyze Email';

  if (data.error) return alert(data.error);

  document.getElementById('outputCard').style.display = 'block';
  const labelBadge = document.getElementById('labelBadge');
  labelBadge.textContent = data.label;
  labelBadge.className = 'badge ' + data.label.toLowerCase();

  document.getElementById('confidence').textContent = (data.confidence*100).toFixed(1) + '%';
  document.getElementById('summary').textContent = data.summary;

  const kwDiv = document.getElementById('keywords');
  kwDiv.innerHTML = '';
  (data.keywords || []).forEach(k => {
    const span = document.createElement('span');
    span.className = 'keyword-pill';
    span.textContent = k;
    kwDiv.appendChild(span);
  });

  // set highlighted HTML into highlight box
  document.getElementById('highlighted').innerHTML = data.highlighted_body || (body || subject);

  // attach current analysis result to download button
  downloadBtn.dataset.analysis = JSON.stringify({
    subject, body, label: data.label, confidence: data.confidence, summary: data.summary, keywords: data.keywords
  });
}

async function downloadReport() {
  const s = downloadBtn.dataset.analysis;
  if (!s) return alert('Please analyze an email first.');
  const payload = JSON.parse(s);

  downloadBtn.disabled = true;
  downloadBtn.textContent = 'Preparing...';

  const res = await fetch('/download', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(payload)
  });

  if (!res.ok) {
    downloadBtn.disabled = false;
    downloadBtn.textContent = 'Download PDF Report';
    return alert('Error generating PDF');
  }

  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'email_analysis.pdf';
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);

  downloadBtn.disabled = false;
  downloadBtn.textContent = 'Download PDF Report';
}

analyzeBtn.addEventListener('click', analyzeEmail);
downloadBtn.addEventListener('click', downloadReport);
clearBtn.addEventListener('click', () => {
  document.getElementById('subject').value = '';
  document.getElementById('body').value = '';
  document.getElementById('outputCard').style.display = 'none';
  downloadBtn.dataset.analysis = '';
});
