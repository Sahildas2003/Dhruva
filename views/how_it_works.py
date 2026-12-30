import html
import streamlit as st
from journey import TRIP_CSS, TRIP_JS, RADAR_NAMES, trip_html, lanes_html
from logos import logo_css
from tailor import check_honesty
from account import current_user
from upload_dialog import open_upload_dialog

# One true line from a made-up resume, and four ways to change it
TRUE_LINE = "Built a Python (basic) model that cut report time by 12%."
TRICKS = {
    "Add a skill": "Built a Python (basic) and Kubernetes model that cut report time by 12%.",
    "Grow the number": "Built a Python (basic) model that cut report time by 45%.",
    "Hide \"basic\"": "Built a Python model that cut report time by 12%.",
    "Just reword it": "Wrote a Python (basic) model that made reports 12% faster.",
}


def use_trick():
    # Put the chosen trick into the box
    picked = st.session_state.get("fool_pick")
    if picked:
        st.session_state["fool_text"] = TRICKS[picked]


@st.fragment
def fool_dhruva():
    # This runs the same check_honesty() that guards every tailored resume
    st.markdown(
        "<div class='fool-h'>Can you fool Dhruva?</div>"
        "<div class='fool-p'>This is the real check that every tailored resume must pass. Change the line, add a lie, and see if you get caught.</div>",
        unsafe_allow_html=True,
    )
    st.session_state.setdefault("fool_text", TRICKS["Add a skill"])
    with st.container(key="fool_box"):
        left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with left:
            st.markdown(f"<div class='true-line'><small>The true line</small>{TRUE_LINE}</div>", unsafe_allow_html=True)
            st.pills("Try a trick", list(TRICKS), key="fool_pick", on_change=use_trick, wrap=True)
            changed = st.text_area("Your version", key="fool_text", max_chars=300, height=90)
        with right:
            problems, _ = check_honesty(TRUE_LINE, changed)
            if not changed.strip():
                st.info("Write a line to check.")
            elif problems:
                reasons = "".join(f"<li>{html.escape(problem)}</li>" for problem in problems)
                st.markdown(f"<div class='verdict bad'><b>Caught.</b>Dhruva sends this back to be fixed:<ul>{reasons}</ul></div>", unsafe_allow_html=True)
            else:
                st.markdown("<div class='verdict good'><b>Passed.</b>No new skills, no new numbers, and nothing hidden.</div>", unsafe_allow_html=True)
    st.caption("The check looks for new skills, new numbers, buzzwords and hidden skill levels. It can't catch every kind of lie, so you always read the resume before you use it.")


# ---------- The page ----------
st.markdown(TRIP_CSS + logo_css(RADAR_NAMES), unsafe_allow_html=True)
st.markdown(trip_html(), unsafe_allow_html=True)
st.html(TRIP_JS, unsafe_allow_javascript=True)

fool_dhruva()

st.markdown(lanes_html(), unsafe_allow_html=True)

st.write("")
st.write("")
with st.container(horizontal=True, horizontal_alignment="center"):
    if st.button("Start my search" if current_user() else "Start free", type="primary", key="how_start"):
        open_upload_dialog()
