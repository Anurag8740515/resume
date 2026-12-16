import html as H
import json
import os

import pdfplumber
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from anthropic import Anthropic

MODEL = "claude-sonnet-5-5"
OWNER = "Anurag Mishra"

st.set_page_config(page_title="Resume Roaster", page_icon="🔥", layout="centered")


# ------------------------------------------------------------------ helpers
def flat(s):
    """HTML ko ek line mein karta hai taaki markdown usse code-block na samjhe."""
    return "".join(line.strip() for line in s.splitlines())


def get_client():
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        try:
            key = st.secrets["ANTHROPIC_API_KEY"]
        except Exception:
            key = None
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY set nahi hai (.streamlit/secrets.toml mein daalo).")
    return Anthropic(api_key=key)


def ask_claude(prompt, max_tokens=2000):
    resp = get_client().messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()


def parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start : end + 1])


def extract_text(file):
    with pdfplumber.open(file) as pdf:
        return "\n".join((p.extract_text() or "") for p in pdf.pages).strip()


# ------------------------------------------------------------------ style
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@400;600;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Bricolage Grotesque', sans-serif; }
#MainMenu, header, footer { visibility: hidden; }
.stApp { background: #17110f; color: #f3e9e2; }
.block-container { max-width: 860px; padding-top: 2rem; }

.hero { padding: 3.5rem 0 1rem; }
.hero .name { font-size: clamp(3.2rem, 11vw, 6.5rem); font-weight: 800; line-height: .95;
              letter-spacing: -2px; color: #f3e9e2; }
.hero .name span { color: #ff5a1f; }
.hero .by { margin-top: 1.1rem; color: #b9a89d; font-size: 1.05rem; }
.hero .by b { color: #ffb27a; font-weight: 600; }
.lead { color: #d8c9bf; font-size: 1.2rem; max-width: 34rem; margin: 1.6rem 0 2.4rem; }

.choices { display: grid; grid-template-columns: 1fr 1.25fr; gap: 1.2rem; }
@media (max-width: 640px) { .choices { grid-template-columns: 1fr; } }
.choice { display: block; text-decoration: none !important; border-radius: 14px;
          padding: 1.8rem 1.6rem; transition: transform .2s, box-shadow .2s; }
.choice:hover { transform: translateY(-4px); }
.choice h3 { margin: 0 0 .5rem; font-size: 1.6rem; font-weight: 800; }
.choice p { margin: 0; font-size: 1rem; line-height: 1.45; }
.choice.build { background: #241a17; border: 1px solid #4a372f; color: #f3e9e2 !important; }
.choice.build p { color: #b9a89d; }
.choice.build:hover { box-shadow: 0 10px 30px rgba(0,0,0,.45); }
.choice.roast { background: #ff5a1f; color: #1a0d07 !important; }
.choice.roast p { color: #3b1a0c; }
.choice.roast:hover { box-shadow: 0 12px 40px rgba(255, 90, 31, .45); }
.foot { margin-top: 3rem; color: