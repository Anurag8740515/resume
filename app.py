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
.foot { margin-top: 3rem; color: #6f5f56; font-size: .85rem; }

.back { color: #ffb27a !important; text-decoration: none; }
.verdict { background: #241a17; border: 1px solid #4a372f; border-radius: 14px;
           padding: 1.2rem 1.4rem; margin: 1rem 0; font-size: 1.1rem; }
.verdict b { color: #ff5a1f; }
.roastbox { background: #ff5a1f; color: #1a0d07; border-radius: 14px;
            padding: 1.3rem 1.5rem; font-size: 1.1rem; line-height: 1.55; font-weight: 600; }
div.stButton > button, div.stDownloadButton > button {
    background: #ff5a1f; color: #1a0d07; border: 0; font-weight: 700; border-radius: 10px; }
div.stButton > button:hover, div.stDownloadButton > button:hover { background: #ff7a45; color: #1a0d07; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

page = st.query_params.get("page", "home")


def back_link():
    st.markdown('<a class="back" href="?page=home" target="_self">← Home</a>', unsafe_allow_html=True)


# ------------------------------------------------------------------ HOME
def home():
    st.markdown(
        flat(
            f"""
            <div class="hero">
              <div class="name">Resume<br><span>Roaster</span></div>
              <div class="by">Hosted by <b>{OWNER}</b></div>
            </div>
            <div class="lead">Resume banana ho to builder, aur sach sunna ho to roast.
            Aapka resume kitna chalega, ye bhi bata denge.</div>
            <div class="choices">
              <a class="choice build" href="?page=builder" target="_self">
                <h3>Resume Banwao</h3>
                <p>Details bharo, clean resume tayyar. Download karke seedha bhejo.</p>
              </a>
              <a class="choice roast" href="?page=roast" target="_self">
                <h3>Resume Roast Karwao</h3>
                <p>PDF upload karo. Score, shortlist hone ka chance, aur bina rehem wala roast.</p>
              </a>
            </div>
            <div class="foot">Made by {OWNER}</div>
            """
        ),
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------ BUILDER
def resume_html(d):
    e = lambda s: H.escape(s or "")

    def lines(s):
        return [l.strip(" -•\t") for l in (s or "").splitlines() if l.strip()]

    contact = " | ".join(
        e(x) for x in [d["email"], d["phone"], d["city"], d["linkedin"], d["github"]] if x
    )
    skills = "".join(f"<span class='chip'>{e(s.strip())}</span>" for s in d["skills"].split(",") if s.strip())

    def block(title, items, bullets=True):
        if not items:
            return ""
        tag = "ul" if bullets else "div"
        inner = "".join(f"<li>{e(i)}</li>" if bullets else f"<p>{e(i)}</p>" for i in items)
        return f"<h2>{title}</h2><{tag}>{inner}</{tag}>"

    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(d['name'])} - Resume</title>
<style>
body{{font-family:Georgia,'Times New Roman',serif;color:#1d1d1d;background:#fff;max-width:780px;margin:30px auto;padding:0 28px;line-height:1.45}}
h1{{margin:0;font-size:32px;letter-spacing:.5px}}
.role{{color:#c2410c;font-size:17px;margin:2px 0 6px}}
.contact{{font-size:13px;color:#555;border-bottom:2px solid #1d1d1d;padding-bottom:10px}}
h2{{font-size:15px;margin:20px 0 6px;color:#c2410c;border-bottom:1px solid #ddd;padding-bottom:3px}}
ul{{margin:4px 0 0 18px;padding:0}} li{{margin-bottom:4px;font-size:14px}} p{{margin:4px 0;font-size:14px}}
.chip{{display:inline-block;border:1px solid #bbb;border-radius:4px;padding:2px 8px;margin:0 6px 6px 0;font-size:13px}}
</style></head><body>
<h1>{e(d['name'] or 'Your Name')}</h1>
<div class="role">{e(d['title'])}</div>
<div class="contact">{contact}</div>
{block('Summary', [d['summary']] if d['summary'].strip() else [], bullets=False)}
{"<h2>Skills</h2>" + skills if skills else ""}
{block('Experience', lines(d['experience']))}
{block('Projects', lines(d['projects']))}
{block('Education', lines(d['education']), bullets=False)}
</body></html>"""


def ai_summary():
    s = st.session_state
    try:
        out = ask_claude(
            "Write a strong 3-sentence professional resume summary (first person implied, no 'I'), "
            f"for: {s.get('b_name','')}, target role: {s.get('b_title','')}. "
            f"Skills: {s.get('b_skills','')}. Experience/projects: {s.get('b_exp','')} {s.get('b_proj','')}. "
            "Return only the summary text.",
            max_tokens=400,
        )
        s["b_summary"] = out
        s["ai_msg"] = ""
    except Exception as ex:
        s["ai_msg"] = f"AI summary nahi bani: {ex}"


def builder():
    back_link()
    st.title("Resume Banwao")
    st.caption("Har section mein ek line = ek point. Neeche live preview dikhega.")

    c1, c2 = st.columns(2)
    name = c1.text_input("Naam", key="b_name")
    title = c2.text_input("Role / Title", key="b_title", placeholder="Python Developer")
    c3, c4 = st.columns(2)
    email = c3.text_input("Email", key="b_email")
    phone = c4.text_input("Phone", key="b_phone")
    c5, c6, c7 = st.columns(3)
    city = c5.text_input("City", key="b_city")
    linkedin = c6.text_input("LinkedIn", key="b_linkedin")
    github = c7.text_input("GitHub", key="b_github")

    skills = st.text_input("Skills (comma se alag)", key="b_skills", placeholder="Python, SQL, Streamlit, Git")
    experience = st.text_area("Experience / Internship (ek line = ek point)", key="b_exp", height=120)
    projects = st.text_area("Projects (ek line = ek point)", key="b_proj", height=120)
    education = st.text_area("Education (ek line = ek entry)", key="b_edu", height=90,
                             placeholder="B.Tech CSE, XYZ University, 2022-2026, CGPA 8.2")

    summary = st.text_area("Summary", key="b_summary", height=100)
    st.button("✨ AI se summary likhwao", on_click=ai_summary)
    if st.session_state.get("ai_msg"):
        st.error(st.session_state["ai_msg"])

    data = dict(name=name, title=title, email=email, phone=phone, city=city, linkedin=linkedin,
                github=github, skills=skills, experience=experience, projects=projects,
                education=education, summary=summary)
    out = resume_html(data)

    st.subheader("Preview")
    components.html(out, height=900, scrolling=True)
    st.download_button("⬇️ Resume download (HTML)", out, file_name="resume.html", mime="text/html")
    st.caption("PDF chahiye? Download ki hui file browser mein kholo, Ctrl + P dabao, 'Save as PDF' chuno.")


# ------------------------------------------------------------------ ROAST
def roast_prompt(resume, level, language, jd):
    jd_part = (
        f"JOB DESCRIPTION:\n{jd}\nFill missing_keywords with important JD keywords absent in the resume."
        if jd.strip()
        else "No job description given; missing_keywords must be []."
    )
    return f"""You are a sharp, funny resume reviewer. Roast intensity: {level}. Language: {language}.
Be harsh but useful: every joke must point at a real problem in the resume.

RESUME:
{resume}

{jd_part}

Reply with ONLY valid JSON, exactly this shape:
{{
 "roast": "3-5 sentence roast",
 "overall": 0-100,
 "shortlist_chance": 0-100,
 "verdict": "one punchy sentence predicting what recruiters will do with this resume",
 "scores": {{"ATS": 0-100, "Impact": 0-100, "Clarity": 0-100, "Formatting": 0-100, "Relevance": 0-100}},
 "strengths": ["..", ".."],
 "weaknesses": ["..", ".."],
 "missing_keywords": [],
 "rewrites": [{{"before": "weak line from resume", "after": "stronger version"}}]
}}
Give exactly 3 rewrites."""


def gauge(value):
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": "%", "font": {"color": "#f3e9e2"}},
            title={"text": "Shortlist hone ka chance", "font": {"color": "#b9a89d", "size": 16}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#6f5f56"},
                "bar": {"color": "#ff5a1f"},
                "bgcolor": "#241a17",
                "borderwidth": 0,
            },
        )
    )
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=280, margin=dict(t=60, b=10, l=30, r=30))
    return fig


def radar(scores):
    labels, values = list(scores.keys()), list(scores.values())
    fig = go.Figure(
        go.Scatterpolar(r=values + values[:1], theta=labels + labels[:1], fill="toself", line_color="#ff5a1f")
    )
    fig.update_layout(
        polar=dict(bgcolor="#241a17", radialaxis=dict(range=[0, 100], visible=True, gridcolor="#4a372f")),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#f3e9e2",
        margin=dict(t=30, b=30),
    )
    return fig


def roast():
    back_link()
    st.title("Resume Roast")

    c1, c2 = st.columns(2)
    level = c1.select_slider("Roast level", ["Mild", "Medium", "Savage"], value="Medium")
    language = c2.radio("Language", ["Hinglish", "English"], horizontal=True)

    uploaded = st.file_uploader("Resume upload karo (PDF)", type="pdf")
    jd = st.text_area("Job description (optional, match check ke liye)", height=110)

    if uploaded and st.button("Roast Me 🔥", use_container_width=True):
        with st.spinner("Resume padh raha hoon..."):
            text = extract_text(uploaded)
        if len(text) < 100:
            st.error("PDF se text nahi mila. Scanned/image wali PDF kaam nahi karegi, text wali PDF daalo.")
            return
        with st.spinner("Roast tayyar ho raha hai..."):
            try:
                st.session_state["result"] = parse_json(ask_claude(roast_prompt(text, level, language, jd)))
            except Exception as ex:
                st.error(f"Gadbad ho gayi: {ex}")
                return

    r = st.session_state.get("result")
    if not r:
        return

    st.plotly_chart(gauge(r["shortlist_chance"]), use_container_width=True)
    st.markdown(f'<div class="verdict"><b>Prediction:</b> {H.escape(r["verdict"])}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="roastbox">{H.escape(r["roast"])}</div>', unsafe_allow_html=True)
    st.metric("Overall score", f'{r["overall"]}/100')
    st.plotly_chart(radar(r["scores"]), use_container_width=True)

    a, b = st.columns(2)
    with a:
        st.subheader("Strengths")
        for s in r["strengths"]:
            st.write(f"- {s}")
    with b:
        st.subheader("Weaknesses")
        for w in r["weaknesses"]:
            st.write(f"- {w}")

    if r.get("missing_keywords"):
        st.subheader("JD se missing keywords")
        st.write(", ".join(f"`{k}`" for k in r["missing_keywords"]))

    st.subheader("Before / After")
    for rw in r["rewrites"]:
        x, y = st.columns(2)
        x.error(rw["before"])
        y.success(rw["after"])


# ------------------------------------------------------------------ router
if page == "builder":
    builder()
elif page == "roast":
    roast()
else:
    home()
