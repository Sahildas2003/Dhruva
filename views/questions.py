import re
import streamlit as st
from account import current_user, has_basics, load_answers, save_answers, load_profile
from night import background_html, constellations_html
from theme import logo_html
from upload_dialog import open_upload_dialog
from question_list import BASIC, MORE, BY_KEY, OPTIONAL, SKIP, STATES, is_asked, is_answered

ASK_CSS = """
<style>
.stApp { background: #070B1E; }
[data-testid="stMain"], [data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stMainBlockContainer"] { max-width: 100vw; padding: 1.2rem clamp(1rem, 4vw, 4rem) 2rem; min-height: 100vh; position: relative; z-index: 1; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { min-height: calc(100vh - 3.2rem); }

.ask-brand { display: flex; align-items: center; gap: 0.7rem; color: #FFFFFF; font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 1.4rem; }
.ask-brand img { border-radius: 9px; }
.st-key-ask_top [data-testid="stText"], .st-key-ask_top [data-testid="stText"] *, .st-key-ask_top button, .st-key-ask_top button p { color: #D6E4FF !important; }

/* ---------- The laptop. It opens once, then the questions change on its screen ---------- */
.st-key-ask_laptop { position: relative; width: min(1180px, 84vw); margin: calc(16vh + 2.6rem) auto 3.4rem; min-height: clamp(420px, 55vh, 620px); padding: 0 clamp(1.4rem, 4vw, 4rem) 1.8rem;
    border: 14px solid #0A0D18; border-top-width: 20px; border-radius: 26px 26px 6px 6px; background: radial-gradient(circle at 85% 0%, #1D4ED8 0%, #14307E 32%, #0B1B4D 66%, #081238 100%);
    box-shadow: 0 0 0 2px #7C88A8, 0 60px 90px -40px #000000, 0 0 120px -10px rgba(59, 130, 246, 0.55); transform-origin: bottom center; animation: lid 1.5s cubic-bezier(.25, .8, .3, 1) 0.25s both; }
.st-key-ask_laptop::before { content: ''; position: absolute; left: 50%; top: -13px; width: 6px; height: 6px; margin-left: -3px; border-radius: 50%; background: #33406B; }
.st-key-ask_laptop::after { content: ''; position: absolute; left: -7%; right: -7%; bottom: -38px; height: 24px; border-radius: 3px 3px 20px 20px; background: radial-gradient(ellipse 70px 9px at 50% 0, #7F8AA8 98%, transparent) no-repeat, linear-gradient(#DDE3F0, #8D98B5); box-shadow: 0 30px 40px -10px rgba(0, 0, 0, 0.7); }
/* The screen lights up after the lid is open */
.st-key-ask_laptop > :last-child { margin: auto 0; padding-top: 1.2rem; }
.st-key-ask_screen { animation: wake 0.7s ease-out 1.5s both; }
.ask-bar { margin: 0 calc(-1 * clamp(1.4rem, 4vw, 4rem)); height: 40px; animation: wake 0.7s ease-out 1.4s both; display: flex; align-items: center; gap: 0.35rem; padding: 0 1.2rem; background: rgba(4, 10, 34, 0.5); border-radius: 10px 10px 0 0; }
.ask-bar i { flex: 1; height: 5px; border-radius: 5px; background: rgba(148, 187, 255, 0.24); transition: background 0.8s, box-shadow 0.8s; }
.ask-bar i.lit { background: #38BDF8; box-shadow: 0 0 9px #38BDF8; }
.ask-bar span { color: #D6E4FF; font-size: 0.86rem; font-weight: 600; margin-left: 0.8rem; white-space: nowrap; }

.ask-q { font-family: 'Fraunces', Georgia, serif; color: #FFFFFF; font-size: clamp(2rem, 3.7vw, 3.7rem); font-weight: 700; line-height: 1.06; letter-spacing: -0.02em; text-wrap: balance; }
.ask-why { color: #C9DBFF; font-size: clamp(1rem, 1.25vw, 1.18rem); line-height: 1.6; margin-top: 0.9rem; max-width: 480px; }

/* ---------- Blue answer boxes ---------- */
.st-key-ask_tiles button { min-height: clamp(80px, 12vh, 118px); border-radius: 22px; background: linear-gradient(135deg, #2563EB, #1E40AF); border: 2px solid #5B9BFF; color: #FFFFFF; box-shadow: 0 16px 30px -16px #000A2E, inset 0 1px 0 rgba(255, 255, 255, 0.25); transition: transform 0.25s, box-shadow 0.25s, border-color 0.25s; }
.st-key-ask_tiles button p { font-size: 1.6rem; font-weight: 600; }
.st-key-ask_tiles button:hover { transform: translateY(-5px); color: #FFFFFF; border-color: #A5F3FC; box-shadow: 0 0 34px -4px #38BDF8; }
.st-key-ask_tiles [data-testid="stBaseButton-primary"], .st-key-ask_tiles button:active { background: linear-gradient(135deg, #67E8F9, #22D3EE) !important; border-color: #CFFAFE; color: #082F49 !important; }

.st-key-ask_type [data-testid="stForm"] { border: 0; padding: 0; }
.st-key-ask_type [data-testid="stTextInputRootElement"] { height: 104px; box-sizing: border-box; border-radius: 22px; background: linear-gradient(135deg, #1E3FAE, #172F86) !important; border: 2px solid #5B9BFF !important; box-shadow: inset 0 3px 14px rgba(2, 8, 40, 0.55); }
.st-key-ask_type [data-testid="stTextInputRootElement"]:focus-within { border-color: #67E8F9 !important; box-shadow: 0 0 34px -4px #38BDF8, inset 0 3px 14px rgba(2, 8, 40, 0.55); }
.st-key-ask_type [data-testid="stTextInputRootElement"] > div { background: transparent !important; }
.st-key-ask_type input { height: 100% !important; line-height: 1.2 !important; font-size: 2.7rem !important; font-weight: 600; padding: 0 1.6rem !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF; caret-color: #67E8F9; background: transparent !important; }
.st-key-ask_type input::placeholder { color: #8FB0F5 !important; -webkit-text-fill-color: #8FB0F5; opacity: 1; }
.st-key-ask_type [data-testid="InputInstructions"] { display: none; }

.st-key-ask_pick [data-testid="stButtonGroup"] button { min-height: 68px; padding: 0 1.7rem; border-radius: 20px; background: linear-gradient(135deg, #2563EB, #1E40AF); border: 2px solid #5B9BFF; color: #FFFFFF; }
.st-key-ask_pick [data-testid="stButtonGroup"] button p { font-size: 1.22rem; font-weight: 600; }
.st-key-ask_pick [data-testid="stButtonGroup"] button:hover { border-color: #A5F3FC; color: #FFFFFF; box-shadow: 0 0 26px -4px #38BDF8; }
.st-key-ask_pick [data-testid="stButtonGroup"] button:is([aria-checked="true"], [aria-pressed="true"], [data-testid="stBaseButton-pillsActive"], [data-selected]) { background: linear-gradient(135deg, #67E8F9, #22D3EE) !important; border-color: #CFFAFE !important; color: #082F49 !important; }
.st-key-ask_pick label p { color: #D6E4FF !important; font-weight: 500; }
.st-key-ask_pick [data-baseweb="select"] > div, .st-key-ask_pick [data-testid="stSelectbox"] [role="group"], .st-key-ask_pick [data-testid="stMultiSelect"] [role="group"] { background: linear-gradient(135deg, #1E3FAE, #172F86) !important; border-color: #5B9BFF !important; color: #FFFFFF !important; border-radius: 14px; }
.st-key-ask_pick [data-testid="stMultiSelect"] [data-baseweb="select"] > div, .st-key-ask_pick [data-testid="stMultiSelect"] [role="group"] { min-height: 76px; border-radius: 20px; font-size: 1.1rem; }
.st-key-ask_pick :is([data-testid="stSelectbox"], [data-testid="stMultiSelect"]) :is(input, svg, button, span, div) { color: #FFFFFF; }
.st-key-ask_pick input { -webkit-text-fill-color: #FFFFFF; } .st-key-ask_pick input::placeholder { color: #A9C4FA !important; -webkit-text-fill-color: #A9C4FA; opacity: 1; }
/* The list that drops down */
[data-testid="stSelectboxVirtualDropdown"], [data-testid="stMultiSelectDropdown"], [data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [role="listbox"] { background: #14307E !important; color: #FFFFFF !important; }
[role="option"], [role="option"] * { color: #FFFFFF !important; } [role="option"]:is(:hover, [aria-selected="true"], [data-focused], [data-highlighted]) { background: #2563EB !important; }

.st-key-ask_next button, .st-key-ask_type [data-testid="stFormSubmitButton"] button { min-height: 3.4rem; border-radius: 999px; padding: 0 2.4rem; background: #38BDF8; border-color: #38BDF8; color: #06263B; }
.st-key-ask_next button p, .st-key-ask_type [data-testid="stFormSubmitButton"] button p { font-size: 1.1rem; font-weight: 600; }
.st-key-ask_next button:hover, .st-key-ask_type [data-testid="stFormSubmitButton"] button:hover { background: #7DD3FC; border-color: #7DD3FC; color: #06263B; }
.st-key-ask_back button, .st-key-ask_back button p, .st-key-ask_skip button, .st-key-ask_skip button p { color: #C9DBFF; }
.st-key-ask_words input { font-size: 1.5rem !important; }
.ask-bad { background: #4C1D3F; border: 1px solid #F472B6; color: #FFE4F1; border-radius: 16px; padding: 0.9rem 1.2rem; font-weight: 500; animation: shake 0.4s; }
.ask-star { width: 130px; height: 130px; margin-bottom: 0.8rem; filter: drop-shadow(0 0 34px #FCD34D); animation: burst 1.2s cubic-bezier(.2, 1.6, .4, 1) both; }
.st-key-ask_done { margin-top: 1.2rem; }

@keyframes lid { 0% { transform: perspective(1700px) rotateX(-91deg); opacity: 0; } 12% { opacity: 1; } 100% { transform: perspective(1700px) rotateX(0); } }
@keyframes wake { from { opacity: 0; } }
/* Two names for the same movement: changing the name makes the browser play it again */
@keyframes popA { from { opacity: 0; transform: translateY(50px) scale(0.9); } }
@keyframes popB { from { opacity: 0; transform: translateY(50px) scale(0.9); } }
@keyframes burst { from { opacity: 0; transform: scale(0) rotate(-140deg); } }
@keyframes shake { 25% { transform: translateX(-8px); } 60% { transform: translateX(7px); } }

@media (max-height: 720px) { .st-key-ask_laptop { min-height: 350px; } }
@media (max-width: 700px) {
    .st-key-ask_laptop { width: 94vw; min-height: 0; margin-top: calc(13vh + 2.6rem); padding: 0 1.4rem 1.6rem; border-width: 9px; border-top-width: 14px; }
    .st-key-ask_laptop::before { top: -10px; } .st-key-ask_laptop::after { left: -2%; right: -2%; bottom: -27px; height: 18px; }
    .st-key-ask_type input { font-size: 2.1rem !important; }
    .st-key-ask_who { display: none; }
}
@media (prefers-reduced-motion: reduce) { .ask-star, .ask-bad, [class*="st-key-ask_"], [class*="st-key-ask_"] * { animation: none !important; transition: none !important; } }
</style>
"""


def read_number(text, question):
    # "85,000", "$85k" and "0.5" are all fine. Returns (number, problem)
    clean = text.strip().lower().replace(",", "").replace("$", "").replace(" ", "")
    found = re.fullmatch(r"(\d+(?:\.\d+)?)(k?)", clean)
    if not found or (found[2] and not question.get("money")):
        return None, "Please type a number, like " + question["hint"] + "."
    number = float(found[1]) * (1000 if found[2] else 1)
    if question.get("money"):
        if 0 < number < 1000:
            return None, "Please type the full yearly amount, like 85,000 or 85k."
        if number > 2_000_000:
            return None, "That looks too high. Please type the yearly amount in US dollars."
        return round(number), None
    least = question.get("least", 0)
    if not least <= number <= question["most"]:
        return None, f"Please type a number from {least} to {question['most']}."
    if question.get("decimals"):
        return number, None
    if number != int(number):
        return None, "Please type a whole number."
    return int(number), None


def show_number(value, question):
    # How a saved answer looks when the person comes back to change it
    if value is None:
        return ""
    if question.get("plain"):
        return str(value)
    return f"{value:,}" if question.get("money") else f"{value:g}"


def questions_for(draft):
    # Three ways to use the laptop: the basic questions, all the empty ones in a row, or just one to change
    todo = st.session_state.get("q_only")
    questions = [BY_KEY[key] for key in todo] if todo else BASIC
    return [question for question in questions if is_asked(question, draft)
            and not (draft.get('education_resume_signature')
                     and question['key'] != st.session_state.get('q_selected')
                     and question['key'] in ('degree', 'school', 'field', 'grad_year', 'gpa', 'past_degree')
                     and is_answered(question, draft))]


def go_to(step):
    st.session_state["q_step"] = step
    _ = st.session_state.pop("q_problem", None)


def answer(key, value, step):
    # A tap saves the answer and moves on by itself
    st.session_state["draft"][key] = value
    save_answers(current_user(), st.session_state["draft"])
    go_to(step + 1)
    if st.session_state.get("q_only") and step + 1 >= len(questions_for(st.session_state["draft"])):
        st.session_state["q_finished"] = True


def sky(step, total):
    side = "A" if step % 2 else "B"
    # The painted picture is sent on its own, so the browser can keep it and only the stars change
    st.markdown(background_html(), unsafe_allow_html=True)
    st.markdown(
        ASK_CSS + f"<style>.ask-left {{ animation: pop{side} 0.65s cubic-bezier(.2, 1.2, .3, 1) both; }}"
        f"[class*='st-key-ask_right'] {{ animation: pop{side} 0.65s cubic-bezier(.2, 1.2, .3, 1) 0.12s both; }}</style>" + constellations_html(step / total),
        unsafe_allow_html=True,
    )


def laptop(step, total, note):
    # Returns the laptop's screen. On top of it: one light for each question
    lights = "".join(f"<i class='{'lit' if i < step else ''}'></i>" for i in range(total))
    lid = st.container(key="ask_laptop")
    lid.markdown(f"<div class='ask-bar'>{lights}<span>{note}</span></div>", unsafe_allow_html=True)
    return lid.container(key="ask_screen")


def top_bar(user):
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="ask_top"):
        st.markdown(f"<div class='ask-brand'>{logo_html(38)}<span>Dhruva</span></div>", unsafe_allow_html=True, width="content")
        with st.container(key="ask_who", width="content"):
            st.text(f"Signed in as {user.removeprefix('mail:')}", width="content")
        extra = "q_only" in st.session_state
        if st.button("Save and close" if extra else "Skip for now", type="tertiary", key="q_skip"):
            if extra:
                finish(user, st.session_state.get("draft", load_answers(user)))
            for old in ("draft", "q_step", "q_problem"):
                _ = st.session_state.pop(old, None)        # the answers are saved, so next time we go on from the first empty one
            st.switch_page("views/home.py")


def finish(user, draft):
    # No job means no current pay and no notice
    if draft.get("has_job") == "No":
        draft["current_pay"], draft["notice_days"] = 0, 0
    save_answers(user, draft)
    _ = st.session_state.pop("draft", None)
    go_to(0)
    st.session_state.pop("q_selected", None)
    if st.session_state.pop("q_only", None):
        # These came from My profile, so go back there
        st.switch_page("views/profile.py")
    st.session_state["answers_done"] = True


def move_on(user, draft, step, last):
    save_answers(user, draft)        # save after every question, so a refresh or "Skip for now" never loses anything
    if last:
        finish(user, draft)
    else:
        go_to(step + 1)
    st.rerun()


def show_question(user):
    if "draft" not in st.session_state:
        st.session_state["draft"] = load_answers(user)
        if not st.session_state.get("q_only") and "q_step" not in st.session_state:
            # Someone who stopped halfway goes on from the first empty question
            basics = questions_for(st.session_state["draft"])
            st.session_state["q_step"] = next((i for i, q in enumerate(basics) if q["kind"] != "optional" and not is_answered(q, st.session_state["draft"])), 0)
    draft = st.session_state["draft"]
    if st.session_state.pop("q_finished", False):
        finish(user, draft)
        st.rerun()
    asked = questions_for(draft)
    if not asked:
        finish(user, draft)
        st.rerun()
    step = min(st.session_state.get("q_step", 0), len(asked) - 1)
    question, last = asked[step], step == len(asked) - 1
    key, kind = question["key"], question["kind"]
    from_profile = bool(st.session_state.get("q_only"))
    next_word = "Save" if from_profile and last else "Next"

    sky(step, len(asked))
    top_bar(user)

    with laptop(step, len(asked), f"{step + 1} of {len(asked)}"):
        left, right = st.columns([1.1, 1], gap="large", vertical_alignment="center")
        with left:
            st.markdown(f"<div class='ask-left'><div class='ask-q'>{question['ask']}</div><div class='ask-why'>{question['why']}</div></div>", unsafe_allow_html=True)
            if step > 0:
                with st.container(key="ask_back"):
                    st.button("← Back", type="tertiary", on_click=go_to, args=(step - 1,), key="q_back")

        with right, st.container(key=f"ask_right_{key}"):
            problem = None
            if kind == "tap":
                with st.container(key="ask_tiles"):
                    for option in question["options"]:
                        chosen = "primary" if draft.get(key) == option else "secondary"
                        st.button(option, type=chosen, width="stretch", key=f"q_{key}_{option}", on_click=answer, args=(key, option, step))

            elif kind == "type":
                with st.container(key="ask_type"), st.form(f"form_{key}", border=False):
                    typed = st.text_input(question["ask"], value=show_number(draft.get(key), question), placeholder=question["hint"], label_visibility="collapsed", key=f"q_{key}")
                    sent = st.form_submit_button(next_word)
                if sent:
                    number, problem = read_number(typed, question)
                    if key == "pay_max" and problem is None and number < draft.get("pay_min", 0):
                        problem = f"Your lowest pay is ${draft['pay_min']:,}, so this should be the same or more."
                    if problem is None:
                        draft[key] = number
                        move_on(user, draft, step, last)

            elif kind == "text":
                with st.container(key="ask_type"), st.container(key="ask_words"), st.form(f"form_{key}", border=False):
                    typed = st.text_input(question["ask"], value=draft.get(key, ""), placeholder=question["hint"], label_visibility="collapsed", key=f"q_{key}", max_chars=120)
                    sent = st.form_submit_button(next_word)
                if sent:
                    if typed.strip():
                        draft[key] = typed.strip()
                        move_on(user, draft, step, last)
                    problem = "Please write an answer, or skip this one."

            else:
                with st.container(key="ask_pick"):
                    if kind == "pick" and len(question["options"]) <= 8:
                        value = st.pills(question["ask"], question["options"], default=draft.get(key), label_visibility="collapsed", key=f"q_{key}", wrap=True)
                    elif kind == "pick":
                        options = question["options"]
                        value = st.selectbox(question["ask"], options, index=options.index(draft[key]) if draft.get(key) in options else None, placeholder="Choose one", label_visibility="collapsed", key=f"q_{key}")
                    elif kind == "many":
                        value = st.pills(question["ask"], question["options"], selection_mode="multi", default=draft.get(key, []), label_visibility="collapsed", key=f"q_{key}", wrap=True)
                    elif kind == "states":
                        value = st.multiselect(question["ask"], STATES, default=draft.get(key, []), placeholder="Type a state, like New Jersey", label_visibility="collapsed", key=f"q_{key}")
                    else:
                        with st.container(key="ask_extra"):
                            value = {}
                            for name, (label, options) in OPTIONAL.items():
                                value[name] = st.selectbox(label, options, index=options.index(draft.get(name, SKIP)), key=f"q_{name}")
                with st.container(key="ask_next"):
                    if st.button("Save my answers" if last and kind == "optional" else next_word, key=f"q_next_{key}"):
                        if kind in ("many", "pick") and not value:
                            problem = "Please choose one." if kind == "pick" else "Please choose at least one."
                        elif kind == "states" and not value and "Remote" not in draft.get("work_styles", []):
                            problem = "Please choose at least one state."
                        else:
                            draft.update(value if kind == "optional" else {key: value})
                            move_on(user, draft, step, last)

            if from_profile and len(asked) > 1:
                with st.container(key="ask_skip"):
                    if st.button("Skip this one", type="tertiary", key=f"q_pass_{key}"):
                        move_on(user, draft, step, last)

            if problem:
                st.markdown(f"<div class='ask-bad'>{problem}</div>", unsafe_allow_html=True)

    if kind in ("type", "text"):
        # Put the cursor in the box, so the person can type right away and press Enter
        st.html(f"<script>/* {key} */ setTimeout(function () {{ const box = document.querySelector('.st-key-ask_type input'); if (box) box.focus({{ preventScroll: true }}); }}, {1900 if step == 0 else 350});</script>", unsafe_allow_javascript=True)


def show_done(user):
    total = len(BASIC)
    sky(total, total)
    top_bar(user)
    with laptop(total, total, "All done"):
        star = "<svg class='ask-star' viewBox='0 0 64 64'><path fill='#FDE68A' d='M32 0 35.5 28.5 64 32 35.5 35.5 32 64 28.5 35.5 0 32 28.5 28.5z'/></svg>"
        st.markdown(
            f"<div class='ask-left'>{star}<div class='ask-q'>You found your star.</div><div class='ask-why'>Every star in the sky is lit, and your answers are saved, so we won't ask again. You can change them any time from My profile.</div></div>",
            unsafe_allow_html=True,
        )
        with st.container(key="ask_done"), st.container(key="ask_next"):
            if st.button("Upload my resume", key="q_upload"):
                st.session_state["after_upload"] = "profile"
                open_upload_dialog()


# ---------- The page ----------
user = current_user()
if user is None:
    st.switch_page("views/sign_in.py")

from resume_education import extract_education, education_review, education_signature
education_profile = load_profile(user) or {}
if (extract_education(education_profile)
        and load_answers(user).get('education_resume_signature') != education_signature(education_profile)):
    st.subheader('Check the education found in your resume')
    education_review(user, education_profile)
    st.stop()

if "answers_done" not in st.session_state and "draft" not in st.session_state and not st.session_state.get("q_only") and has_basics(user):
    # The page was refreshed in the middle of the extra questions: go back to the list, everything is saved
    st.switch_page("views/profile.py")

if st.session_state.get("answers_done") and not st.session_state.get("q_only"):
    show_done(user)
else:
    show_question(user)
