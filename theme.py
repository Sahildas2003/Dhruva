import os
import base64
import streamlit as st

LOGO_PATH = "assets/logo.svg"

# ---------- Clothes for the page (CSS) - only OUR OWN text goes in unsafe_allow_html ----------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;500;600&display=swap');
/* Use the whole screen, with a little breathing room on both sides */
[data-testid="stMainBlockContainer"] {
    max-width: 100%;
    padding-left: clamp(1rem, 4vw, 5rem);
    padding-right: clamp(1rem, 4vw, 5rem);
}
/* Hide Streamlit's own top bar: we have our own menu */
[data-testid="stHeader"] {
    display: none;
}
[data-testid="stMainBlockContainer"] {
    padding-top: 1.2rem;
}
/* How wide the page is: the whole window, or what the open side bar leaves */
:root { --page: 100vw; }
@media (min-width: 769px) { .stApp:has([data-testid="stSidebar"][data-collapsed="false"]) { --page: calc(100vw - 272px); } }
/* Our menu bar */
.brand {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.6rem;
    font-weight: 700;
    color: #0F172A;
}
.brand img {
    border-radius: 9px;
}
[data-testid="stPageLink"] a {
    justify-content: center;
}
[data-testid="stPageLink"] p {
    font-weight: 500;
    font-size: 1rem;
}
/* The menu: words only, no little icons, so it fits in half a screen */
.st-key-nav [data-testid="stIconMaterial"], .st-key-nav [data-testid="stPageLink"] span:has(> [data-testid="stIconMaterial"]) {
    display: none;
}
.st-key-nav [data-testid="stMarkdownContainer"] {
    margin-bottom: 0;
}
.st-key-nav_links, .st-key-nav_actions {
    gap: 0.3rem 0.5rem;
}
.nav-line {
    border-top: 1px solid #E7E5DF;
    margin: 0.2rem 0 0.5rem 0;
}
.footer {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    color: #64748B;
    font-size: 0.9rem;
    border-top: 1px solid #E7E5DF;
    margin-top: 4rem;
    padding-top: 1.5rem;
}
.footer img {
    border-radius: 6px;
}
/* The upload popup */
.dlg-steps {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 1rem;
}
.dlg-step {
    font-size: 0.85rem;
    font-weight: 600;
    color: #94A3B8;
    white-space: nowrap;
}
.dlg-step.on {
    color: #4338CA;
}
.dlg-line {
    flex: 1;
    border-top: 2px dashed #CBD5E1;
}
[data-testid="stFileUploaderDropzone"] {
    border: 2px dashed #A5B4FC;
    background: #EEF2FF;
    border-radius: 16px;
    padding: 2rem 1rem;
}
/* Rounder, friendlier buttons */
.stButton button, .stLinkButton a, .stDownloadButton button {
    border-radius: 10px;
    font-weight: 600;
}
.step-card {
    background: #FFFFFF;
    border: 1px solid #E7E5DF;
    border-radius: 18px;
    padding: 1.3rem;
    min-height: 170px;
}
.step-card h3 {
    margin: 0.3rem 0 0.4rem 0;
    font-size: 1.1rem;
    color: #0F172A;
}
.step-card p {
    color: #475569;
    font-size: 0.95rem;
    margin: 0;
}
.badge {
    display: inline-block;
    background: #FFFFFF;
    border: 1px solid #E7E5DF;
    border-radius: 999px;
    padding: 0.3rem 0.8rem;
    margin: 0.25rem;
    font-size: 0.85rem;
    color: #334155;
}
</style>
"""


def logo_html(width=90):
    # Turn the SVG logo into letters (base64) so it always shows
    if not os.path.exists(LOGO_PATH):
        return ""
    with open(LOGO_PATH, "rb") as file:
        logo_code = base64.b64encode(file.read()).decode()
    return f"<img src='data:image/svg+xml;base64,{logo_code}' width='{width}' alt='Dhruva logo'>"


def image_html(path, alt, css_class=""):
    # Any photo (jpg/png) folded into the page as letters, like the logo
    if not os.path.exists(path):
        return ""
    kind = "png" if path.lower().endswith(".png") else "jpeg"
    with open(path, "rb") as file:
        code = base64.b64encode(file.read()).decode()
    return f"<img src='data:image/{kind};base64,{code}' alt='{alt}' class='{css_class}'>"


def step_card(icon, title, text):
    st.markdown(
        f"<div class='step-card'><div style='font-size:2rem'>{icon}</div><h3>{title}</h3><p>{text}</p></div>",
        unsafe_allow_html=True,
    )