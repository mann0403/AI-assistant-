"""Look and feel of the app: background, header banner, cards, tabs and buttons.

Only CSS lives here, so the UI member can change colours without touching app logic.
Main colours are at the top; change them to restyle the whole app.
"""
from __future__ import annotations

import streamlit as st

PRIMARY = "#6C4CF1"   # purple
SECONDARY = "#FF7A9A"  # pink
ACCENT = "#22C3E6"     # sky blue

CUSTOM_CSS = f"""
<style>
/* ---------- Page background: soft colourful gradient with gentle glows ---------- */
.stApp {{
    background:
        radial-gradient(circle at 8% 12%, rgba(108, 76, 241, 0.18) 0, transparent 38%),
        radial-gradient(circle at 92% 8%, rgba(255, 122, 154, 0.20) 0, transparent 35%),
        radial-gradient(circle at 85% 92%, rgba(34, 195, 230, 0.16) 0, transparent 40%),
        linear-gradient(160deg, #F7F5FF 0%, #FDF2F8 55%, #EEF9FF 100%);
    background-attachment: fixed;
}}
[data-testid="stHeader"] {{ background: transparent; }}

/* ---------- Main content sits on a frosted white card ---------- */
.block-container {{
    background: rgba(255, 255, 255, 0.72);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(108, 76, 241, 0.12);
    border-radius: 24px;
    box-shadow: 0 12px 40px rgba(60, 40, 140, 0.10);
    padding: 2rem 2.2rem 2.5rem;
    margin-top: 1.5rem;
    margin-bottom: 2rem;
}}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #EFEAFF 0%, #FCEFF5 100%);
    border-right: 1px solid rgba(108, 76, 241, 0.15);
}}

/* ---------- Header banner ---------- */
.hero {{
    background: linear-gradient(120deg, {PRIMARY} 0%, #9B5CF6 45%, {SECONDARY} 100%);
    color: #FFFFFF;
    border-radius: 20px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1.4rem;
    box-shadow: 0 10px 30px rgba(108, 76, 241, 0.30);
}}
.hero h1 {{ color: #FFFFFF; font-size: 2rem; margin: 0 0 0.35rem 0; padding: 0; }}
.hero p {{ color: rgba(255, 255, 255, 0.92); font-size: 1rem; margin: 0; }}
.hero .chips {{ margin-top: 0.9rem; display: flex; flex-wrap: wrap; gap: 0.45rem; }}
.hero .chip {{
    background: rgba(255, 255, 255, 0.20);
    border: 1px solid rgba(255, 255, 255, 0.35);
    border-radius: 999px;
    padding: 0.2rem 0.75rem;
    font-size: 0.85rem;
}}

/* ---------- Tabs as rounded pills ---------- */
.stTabs [data-baseweb="tab-list"] {{ gap: 0.4rem; flex-wrap: wrap; border-bottom: none; }}
.stTabs [data-baseweb="tab"] {{
    background: #FFFFFF;
    border: 1px solid rgba(108, 76, 241, 0.18);
    border-radius: 999px;
    padding: 0.45rem 1rem;
    height: auto;
}}
.stTabs [aria-selected="true"] {{
    background: linear-gradient(120deg, {PRIMARY}, #9B5CF6);
    color: #FFFFFF !important;
    border-color: transparent;
}}
.stTabs [aria-selected="true"] p {{ color: #FFFFFF !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* ---------- Buttons ---------- */
.stButton > button, .stFormSubmitButton > button {{
    border-radius: 12px;
    font-weight: 600;
    transition: transform 0.12s ease, box-shadow 0.12s ease;
}}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(120deg, {PRIMARY}, {SECONDARY});
    border: none;
    color: #FFFFFF;
    box-shadow: 0 6px 18px rgba(108, 76, 241, 0.30);
}}
.stButton > button:hover, .stFormSubmitButton > button:hover {{ transform: translateY(-1px); }}

/* ---------- Inputs, expanders, chat bubbles ---------- */
.stTextArea textarea, .stTextInput input {{ border-radius: 12px; }}
[data-testid="stExpander"] {{
    background: rgba(255, 255, 255, 0.85);
    border-radius: 14px;
}}
[data-testid="stChatMessage"] {{
    background: rgba(255, 255, 255, 0.90);
    border: 1px solid rgba(108, 76, 241, 0.10);
    border-radius: 16px;
    padding: 0.8rem 1rem;
}}

/* ---------- Phones: less padding so text has room ---------- */
@media (max-width: 640px) {{
    .block-container {{ padding: 1rem 0.9rem 1.5rem; border-radius: 16px; margin-top: 0.5rem; }}
    .hero {{ padding: 1.1rem 1.1rem; }}
    .hero h1 {{ font-size: 1.45rem; }}
}}
</style>
"""

HERO_HTML = """
<div class="hero">
  <h1>📚 AI Study &amp; Exam Assistant</h1>
  <p>Upload study material, understand it faster, analyse previous papers, and practise for exams.</p>
  <div class="chips">
    <span class="chip">💬 Ask Anything</span>
    <span class="chip">📝 Summaries</span>
    <span class="chip">🎓 PYQ analysis</span>
    <span class="chip">✅ Quizzes</span>
  </div>
</div>
"""


def apply_custom_style() -> None:
    """Add the custom CSS to the page. Call once, near the top of app.py."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def show_header() -> None:
    """Colourful banner that replaces the plain st.title."""
    st.markdown(HERO_HTML, unsafe_allow_html=True)
