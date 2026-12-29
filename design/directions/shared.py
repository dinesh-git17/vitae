"""Contact card and preview notice, shared by the design studies."""
from urllib.parse import quote

VCARD = "\r\n".join([
    "BEGIN:VCARD", "VERSION:3.0", "N:Dawonauth;Dinesh;;;", "FN:Dinesh Dawonauth",
    "TITLE:Machine Learning Engineer", "EMAIL;TYPE=INTERNET:din@dins.dev",
    "URL:https://dineshd.cv", "URL:https://www.linkedin.com/in/dineshsdawonauth",
    "URL:https://github.com/dinesh-git17", "END:VCARD", ""])

VCARD_URI = "data:text/vcard;charset=utf-8," + quote(VCARD)
PREVIEW = """<script>if (self !== top) document.addEventListener('click', e => {
  const a = e.target.closest('a[download], a[href^="mailto:"]'); if (!a) return; e.preventDefault();
  const t = a.dataset.t ||= a.textContent; a.textContent = a.download ? 'Works on the real site' : 'din@dins.dev'; clearTimeout(a.k); a.k = setTimeout(() => { a.textContent = t; }, 2400);
});</script>
"""
