import os
import streamlit as st

PHOTO_PATH = "assets/sahil.jpg"
LINKEDIN_URL = "https://www.linkedin.com/in/sahil-das-11a43023b"
GITHUB_URL = "https://github.com/Sahildas2003"

st.header("👤 About the creator")

col_photo, col_text = st.columns([1, 2])
with col_photo:
    if os.path.exists(PHOTO_PATH):
        st.image(PHOTO_PATH, width=220)
    else:
        st.info("📸 Photo coming soon")

with col_text:
    st.subheader("Hi, I'm Sahil Das 👋")
    st.write(
        "I'm a Machine Learning master's student at Stevens Institute of Technology, "
        "graduating in December 2026, with a bachelor's degree in Mathematics. "
        "I build end-to-end ML and LLM systems, from data and models to APIs and dashboards."
    )
    st.write(
        "I built Dhruva because job hunting as a new grad is confusing. Every job asks for "
        "something different, and it's hard to know where you really fit. I wanted a tool that is "
        "honest: real jobs, real match scores, and a tailored resume that never adds skills you don't have."
    )
    st.write(
        "I designed, coded and tested it myself, using AI tools as a learning assistant along the way. "
        "While testing it with my own resume, it even caught a typo in my phone number!"
    )

    link1, link2 = st.columns(2)
    with link1:
        st.link_button("💼 LinkedIn", LINKEDIN_URL)
    with link2:
        st.link_button("🐙 GitHub", GITHUB_URL)

st.markdown("#### ⭐ Why the name Dhruva?")
st.write(
    "In an old Indian story, a young boy named Dhruva never gave up, "
    "and he became the pole star: the one star that stays in the same place "
    "while every other star moves. For hundreds of years, travelers used it to find their way. "
    "The job hunt can feel confusing and lonely, so I wanted this app to be a steady guide: "
    "it shows the jobs that really fit you and helps you apply honestly."
)