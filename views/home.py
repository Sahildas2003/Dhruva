import os
import random
import streamlit as st
from theme import logo_html, image_html
from upload_dialog import open_upload_dialog
from faq import faq_section_html
from icons import icon
from landing import (LANDING_CSS, SCROLL_JS, FEATURED, TRY_SKILLS, hello_html, company_line_html, numbers_html, tour_html,
                     score_html, roles_html, who_html)
from logos import logo_css
from roles import suggest_roles
from account import current_user

HERO_PHOTO = "assets/hero.jpg"


def make_stars(count, seed, width=1400, height=360):
    # One tiny dot, copied many times with box-shadow: "x y color"
    rng = random.Random(seed)
    stars = []
    for _ in range(count):
        stars.append(f"{rng.randint(0, width)}px {rng.randint(0, height)}px #FFFFFF")
    return ", ".join(stars)


HOME_CSS = f"""
<style>
.home, .home p, .home div, .home span {{ font-family: 'Inter', sans-serif; }}
.serif, .serif span {{ font-family: 'Fraunces', Georgia, serif !important; color: #0F172A; letter-spacing: -0.02em; }}
.eyebrow {{ font-size: 0.8rem; font-weight: 600; letter-spacing: 0.14em; color: #4338CA; text-transform: uppercase; border-left: 3px solid #4338CA; padding-left: 0.6rem; margin: 2.5rem 0 1rem 0; }}
.hero-h1 {{ font-size: 4rem; line-height: 1.05; font-weight: 700; margin: 0 0 1.2rem 0; }}
.hero-h1 .star {{ color: #D99A0B; }}
.hero-p {{ font-size: 1.2rem; line-height: 1.6; color: #475569; margin-bottom: 1.4rem; max-width: 560px; }}
.mock-wrap {{ position: relative; margin-top: 2.5rem; padding: 1.5rem; background: #F1EFEA; border-radius: 28px; }}
.mock {{ background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 20px; padding: 1.2rem; box-shadow: 0 20px 50px rgba(15, 23, 42, 0.08); }}
.mock-head {{ display: flex; justify-content: space-between; align-items: center; font-weight: 600; color: #0F172A; margin-bottom: 0.8rem; }}
.muted {{ color: #64748B; font-weight: 400; font-size: 0.85rem; }}
.mock-row {{ display: flex; align-items: center; gap: 0.8rem; padding: 0.8rem 0; border-top: 1px solid #F1EFEA; }}
.logo-dot {{ width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-weight: 700; flex-shrink: 0; }}
.mock-row .info {{ flex: 1; line-height: 1.35; color: #0F172A; font-size: 0.95rem; }}
.mock-row .right {{ text-align: right; }}
.stars {{ color: #D99A0B; letter-spacing: 2px; }}
.score {{ display: inline-block; margin-left: 0.5rem; background: #EEF2FF; color: #4338CA; border-radius: 999px; padding: 0.1rem 0.6rem; font-weight: 600; font-size: 0.85rem; }}
.float-card {{ position: absolute; left: -1.2rem; bottom: -1.6rem; background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 16px; padding: 0.9rem 1.1rem; box-shadow: 0 16px 40px rgba(15, 23, 42, 0.12); animation: bob 5s ease-in-out infinite; }}
.float-card b {{ color: #0F172A; }}
@keyframes bob {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-6px); }} }}
.photo-wrap {{ position: relative; margin-top: 2rem; padding: 1.2rem; background: #F1EFEA; border-radius: 28px; }}
.hero-photo {{ width: 100%; height: 470px !important; object-fit: cover !important; border-radius: 20px; display: block; }}
.ui-card {{ position: absolute; background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 16px; box-shadow: 0 16px 40px rgba(15, 23, 42, 0.14); padding: 0.9rem 1.1rem; color: #0F172A; }}
.prompt-card {{ top: 2.4rem; right: -1.4rem; display: flex; align-items: center; gap: 0.7rem; font-weight: 500; animation: bob 6s ease-in-out infinite; }}
.prompt-card .go {{ width: 30px; height: 30px; border-radius: 50%; background: #0F172A; color: #FFFFFF; display: flex; align-items: center; justify-content: center; }}
.result-card {{ bottom: 2.4rem; right: -1.4rem; width: 290px; animation: bob 6s ease-in-out infinite 1.5s; }}
.result-card .big {{ font-family: 'Fraunces', Georgia, serif; font-size: 1.5rem; font-weight: 700; margin: 0.2rem 0 0.6rem 0; }}
.result-card .line {{ display: flex; justify-content: space-between; border-top: 1px solid #F1EFEA; padding: 0.45rem 0; font-size: 0.9rem; }}
.result-card .ok {{ color: #059669; font-weight: 700; }}
.logo-strip {{ text-align: center; margin: 4.5rem 0 1rem 0; }}
.logo-strip .label {{ font-size: 0.8rem; letter-spacing: 0.14em; color: #64748B; font-weight: 600; margin-bottom: 1rem; }}
.logo-strip .names span {{ display: inline-block; margin: 0.4rem 1.1rem; font-size: 1.3rem; font-weight: 600; color: #94A3B8; }}
.band {{ background: #F1EFEA; border-radius: 28px; padding: 2.5rem; margin: 3rem 0; }}
.facts {{ display: grid; grid-template-columns: 1.3fr 1fr 1fr 1fr; gap: 1.5rem; align-items: end; }}
.facts .big {{ font-size: 2rem; line-height: 1.2; font-weight: 700; }}
.fact {{ border-bottom: 2px solid #4338CA; padding-bottom: 0.6rem; }}
.fact b {{ display: block; font-size: 2rem; color: #0F172A; }}
.fact small {{ color: #475569; font-size: 0.95rem; }}
.section-h2 {{ font-size: 3rem; line-height: 1.1; font-weight: 700; margin: 0 0 1rem 0; }}
.section-p {{ font-size: 1.1rem; color: #475569; max-width: 640px; margin-bottom: 2rem; }}
.compare {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; }}
.compare-card {{ border-radius: 24px; padding: 2rem; }}
.compare-card h4 {{ margin: 0 0 1rem 0; color: #0F172A; font-size: 1.25rem; }}
.compare-card div {{ margin: 0.7rem 0; color: #334155; font-size: 1.05rem; }}
.alone {{ background: #F1EFEA; }}
.with {{ background: #ECFDF5; border: 1px solid #A7F3D0; }}
.steps {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 2rem; margin-bottom: 1rem; }}
.step-num {{ display: flex; align-items: center; gap: 0.8rem; color: #4338CA; font-weight: 600; letter-spacing: 0.1em; margin-bottom: 0.8rem; }}
.step-num::after {{ content: ""; flex: 1; border-top: 1px solid #CBD5E1; }}
.step h4 {{ font-size: 1.3rem; margin: 0 0 0.4rem 0; color: #0F172A; }}
.step p {{ color: #475569; margin: 0; }}
.features {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.2rem; }}
.feature {{ background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 20px; padding: 1.5rem; transition: transform 0.25s, box-shadow 0.25s; }}
.feature:hover {{ transform: translateY(-4px); box-shadow: 0 16px 40px rgba(15, 23, 42, 0.08); }}
.feature .icon {{ width: 48px; height: 48px; border-radius: 14px; background: #EEF2FF; border: 1px solid #E0E7FF; color: #4338CA; display: flex; align-items: center; justify-content: center; margin-bottom: 1rem; }}
.feature h4 {{ margin: 0 0 0.4rem 0; color: #0F172A; font-size: 1.1rem; }}
.feature p {{ margin: 0; color: #475569; font-size: 0.95rem; line-height: 1.55; }}
.soon {{ font-size: 0.7rem; background: #FEF3C7; color: #92400E; border-radius: 999px; padding: 0.1rem 0.5rem; margin-left: 0.4rem; vertical-align: middle; }}
.night {{ position: relative; overflow: hidden; border-radius: 28px; padding: 4rem 2rem 3rem 2rem; text-align: center; margin-top: 4rem; background: radial-gradient(ellipse at bottom, #1B2A6B 0%, #0A0F2C 60%, #05081C 100%); }}
.night .dots {{ position: absolute; top: 0; left: 0; width: 1px; height: 1px; border-radius: 50%; box-shadow: {make_stars(160, 7)}; animation: twinkle 5s ease-in-out infinite; }}
@keyframes twinkle {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
.night .inner {{ position: relative; z-index: 1; }}
.night h2 {{ font-family: 'Fraunces', Georgia, serif; color: #FFFFFF; font-size: 2.8rem; margin: 1rem 0 0.6rem 0; }}
.night p {{ color: #C7CCE6; font-size: 1.1rem; margin: 0; }}
@media (max-width: 800px) {{
    .hero-h1 {{ font-size: 2.6rem; }}
    .section-h2 {{ font-size: 2.1rem; }}
    .facts, .compare, .steps, .features {{ grid-template-columns: 1fr; }}
    .float-card, .ui-card {{ position: static; margin-top: 1rem; width: auto; }}
}}
</style>
"""

HERO_RIGHT_HTML = """
<div class="home mock-wrap">
  <div class="mock">
    <div class="mock-head"><span>Example star map</span><span class="muted">Example results</span></div>
    <div class="mock-row"><div class="logo-dot" style="background:#ECFDF5;color:#047857">D</div><div class="info"><b>Data Scientist</b><br><span class="muted">Databricks · Remote, US</span></div><div class="right"><span class="stars">★★★</span><span class="score">82%</span></div></div>
    <div class="mock-row"><div class="logo-dot" style="background:#EEF2FF;color:#4338CA">O</div><div class="info"><b>Machine Learning Engineer</b><br><span class="muted">OpenAI · Seattle (Remote)</span></div><div class="right"><span class="stars">★★☆</span><span class="score">75%</span></div></div>
    <div class="mock-row"><div class="logo-dot" style="background:#FFF7ED;color:#C2410C">P</div><div class="info"><b>ML Engineer II</b><br><span class="muted">Pinterest · Remote, US</span></div><div class="right"><span class="stars">★★☆</span><span class="score">67%</span></div></div>
  </div>
  <div class="float-card">✅ <b>Tailored resume ready</b><br><span class="muted">Honesty check passed · 0 new skills added</span></div>
</div>
"""


def hero_right_html():
    # With a photo in assets/hero.jpg: photo + floating Dhruva cards. Without: the product preview
    if not os.path.exists(HERO_PHOTO):
        return HERO_RIGHT_HTML
    photo = image_html(HERO_PHOTO, "A job seeker using Dhruva on a laptop", "hero-photo")
    return f"""
<div class="home photo-wrap">
  {photo}
  <div class="ui-card prompt-card">Find ML roles that fit my resume <span class="go">↑</span></div>
  <div class="ui-card result-card">
    <div class="muted">Example star map</div>
    <div class="big">3 great fits found.</div>
    <div class="line"><span>Tailored resume</span><span class="ok">✓</span></div>
    <div class="line"><span>Honesty check passed</span><span class="ok">✓</span></div>
  </div>
</div>
"""


COMPARE_HTML = """
<div class="home">
  <div class="eyebrow">Why Dhruva</div>
  <div class="serif section-h2">Stop guessing.<br>Start applying where you fit.</div>
  <div class="compare">
    <div class="compare-card alone"><h4>Doing it alone</h4>
      <div>✕ &nbsp;Scrolling job boards every night</div>
      <div>✕ &nbsp;Guessing if you're qualified</div>
      <div>✕ &nbsp;Rewriting your resume by hand for every role</div>
      <div>✕ &nbsp;Worrying an AI tool added things that aren't true</div>
    </div>
    <div class="compare-card with"><h4>With Dhruva</h4>
      <div>✓ &nbsp;Real openings from top company job boards</div>
      <div>✓ &nbsp;A fit rating with the reason behind it</div>
      <div>✓ &nbsp;A tailored resume for each role in seconds</div>
      <div>✓ &nbsp;An honesty check on every line before you download</div>
    </div>
  </div>
</div>
"""

FEATURES_HTML = f"""
<div class="home">
  <div class="eyebrow">Features</div>
  <div class="serif section-h2">Everything you need,<br>nothing you can't trust.</div>
  <div class="features">
    <div class="feature"><div class="icon">{icon('sparkles', 24)}</div><h4>Skill constellation</h4><p>See your skills drawn as your own constellation, with the ones that power your best role shining brightest.</p></div>
    <div class="feature"><div class="icon">{icon('target', 24)}</div><h4>Honest fit, with reasons</h4><p>Great fit, stretch, or not yet: every job explains why, from the years asked to a PhD requirement.</p></div>
    <div class="feature"><div class="icon">{icon('pen', 24)}</div><h4>Resume tailoring</h4><p>Your resume rewritten for each role, highlighting what matters to that job, in a clear human voice.</p></div>
    <div class="feature"><div class="icon">{icon('shield', 24)}</div><h4>Honesty check</h4><p>Code checks every tailored resume: no new skills, no new numbers, your dates and contact details unchanged.</p></div>
    <div class="feature"><div class="icon">{icon('lock', 24)}</div><h4>Private by design</h4><p>Your file is deleted after reading. Your email and phone are hidden before any AI sees your resume.</p></div>
    <div class="feature"><div class="icon">{icon('route', 24)}</div><h4>Application tracker</h4><p>See every job you applied to, and mark it as applied, interview, selected or rejected.</p></div>
  </div>
</div>
"""

FINAL_HTML = f"""
<div class="night">
  <div class="dots"></div>
  <div class="inner">
    {logo_html(72)}
    <h2>Ready to find your North Star?</h2>
    <p>Create a free account and upload your resume.</p>
  </div>
</div>
"""



@st.fragment
def try_it():
    # A small free taste. @st.fragment means only this box refreshes, not the whole page
    st.markdown(
        "<div class='try-h'>Try it now. No sign-in.</div>"
        "<div class='try-p'>Tap a few skills you have and see which tech roles they point to.</div>",
        unsafe_allow_html=True,
    )
    with st.container(key="try_box"):
        left, right = st.columns([1, 1.15], gap="large")
        with left:
            picked = st.pills("Your skills", TRY_SKILLS, selection_mode="multi", default=["Python", "SQL"], key="try_skills", wrap=True)
            st.caption("Your real resume gives a much fuller picture than a few taps.")
        with right:
            if picked:
                st.markdown(roles_html(suggest_roles(", ".join(picked))), unsafe_allow_html=True)
            else:
                st.info("Tap at least one skill to see your roles.")


# ---------- The page ----------
START = "Start my search" if current_user() else "Start free"
st.markdown(HOME_CSS + LANDING_CSS + logo_css(FEATURED), unsafe_allow_html=True)

# 1. Welcome: the headline, the laptop with a profile and moving job cards, and the company logos popping up
st.markdown(hello_html(), unsafe_allow_html=True)
with st.container(horizontal=True, key="hello_buttons"):
    if st.button(START, type="primary", key="hello_start"):
        open_upload_dialog()
    if st.button("See today's jobs", key="hello_how"):
        st.switch_page("views/jobs.py")
# 2. The tour: the same laptop travels down the page, then changes at each step
st.markdown(tour_html(), unsafe_allow_html=True)
st.markdown(company_line_html(), unsafe_allow_html=True)
st.markdown(numbers_html(), unsafe_allow_html=True)

# 3. The score, and a free try
st.markdown(score_html(), unsafe_allow_html=True)
try_it()

# 4. Who it's for
st.markdown(who_html(), unsafe_allow_html=True)

# 5. Why Dhruva
st.markdown(f"<div class='reveal'>{COMPARE_HTML}</div>", unsafe_allow_html=True)
st.markdown(f"<div class='reveal'>{hero_right_html()}</div>", unsafe_allow_html=True)
st.markdown(f"<div class='reveal'>{FEATURES_HTML}</div>", unsafe_allow_html=True)
st.markdown(faq_section_html(), unsafe_allow_html=True)

st.markdown(FINAL_HTML, unsafe_allow_html=True)
st.write("")
c1, c2, c3 = st.columns([2, 1.2, 2])
with c2:
    if st.button(START, type="primary", width="stretch", key="start_bottom"):
        open_upload_dialog()
st.html(SCROLL_JS, unsafe_allow_javascript=True)
