import re
import html
import streamlit as st
from flow import flow_bar, page_header, need_resume
from skills import find_skills
from roles import suggest_roles
from tailor import hide_contacts
from constellation import skill_constellation_svg
from upload_dialog import open_upload_dialog

DISCOVER_CSS = """
<style>
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-bottom: 1.5rem; }
.stat-card { background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 18px; padding: 1.1rem 1.3rem; }
.stat-card b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: 2.2rem; color: #0F172A; line-height: 1.1; }
.stat-card small { color: #475569; font-size: 0.95rem; }
.section { font-family: 'Fraunces', Georgia, serif; font-size: 1.8rem; font-weight: 700; color: #0F172A; margin: 2.2rem 0 0.3rem 0; }
.section-sub { color: #475569; margin-bottom: 1rem; }
.roles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.role-card { position: relative; background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 20px; padding: 1.4rem; transition: transform 0.25s, box-shadow 0.25s; }
.role-card:hover { transform: translateY(-4px); box-shadow: 0 16px 40px rgba(15, 23, 42, 0.08); }
.role-card.best { border: 2px solid #4338CA; }
.best-tag { position: absolute; top: -0.75rem; left: 1.2rem; background: #4338CA; color: #FFFFFF; font-size: 0.75rem; font-weight: 600; border-radius: 999px; padding: 0.2rem 0.7rem; }
.ring { width: 84px; height: 84px; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-bottom: 0.9rem; }
.ring span { width: 66px; height: 66px; border-radius: 50%; background: #FFFFFF; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.1rem; color: #0F172A; }
.role-card h4 { margin: 0 0 0.3rem 0; color: #0F172A; font-size: 1.15rem; }
.role-card .count { color: #475569; font-size: 0.9rem; margin-bottom: 0.7rem; }
.chip { display: inline-block; border-radius: 999px; padding: 0.12rem 0.55rem; margin: 0.12rem; font-size: 0.8rem; }
.chip-have { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
.chip-miss { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.contact { background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 20px; padding: 1.2rem 1.4rem; }
.contact-row { display: flex; align-items: center; gap: 0.7rem; padding: 0.5rem 0; color: #0F172A; border-bottom: 1px solid #F1EFEA; }
.contact-row:last-child { border-bottom: none; }
.warn { color: #B45309; font-size: 0.9rem; }
@media (max-width: 800px) { .stats, .roles { grid-template-columns: 1fr; } }
</style>
"""


def chips(skills, kind, limit=6):
    # Show at most `limit` skills as pills, then "+N more"
    pills = []
    for skill in skills[:limit]:
        pills.append(f"<span class='chip chip-{kind}'>{html.escape(skill)}</span>")
    if len(skills) > limit:
        pills.append(f"<span class='chip chip-{kind}'>+{len(skills) - limit} more</span>")
    return "".join(pills)


def role_card_html(role, best):
    # A circular progress ring: conic-gradient paints `score` percent of the circle in indigo
    degrees = round(role["score"] * 3.6)
    total = len(role["have"]) + len(role["to_learn"])
    tag = "<div class='best-tag'>⭐ Best match</div>" if best else ""
    return (
        f"<div class='role-card {'best' if best else ''}'>{tag}"
        f"<div class='ring' style='background: conic-gradient(#4338CA {degrees}deg, #ECEAE4 0deg)'><span>{role['score']}%</span></div>"
        f"<h4>{html.escape(role['role'])}</h4>"
        f"<div class='count'>You have {len(role['have'])} of {total} key skills</div>"
        f"<div>{chips(role['have'], 'have')}</div>"
        f"<div style='margin-top:0.4rem'>{chips(role['to_learn'], 'miss', limit=4)}</div>"
        "</div>"
    )


def contact_html(contacts):
    rows = []
    for value in contacts.values():
        icon = "✉️" if "@" in value else "📞"
        warning = ""
        digits = re.sub(r"\D", "", value)
        if value.strip().startswith("+1") and len(digits) != 11:
            warning = "<span class='warn'>⚠️ looks like a digit is missing or extra</span>"
        rows.append(f"<div class='contact-row'>{icon} <b>{html.escape(value)}</b> {warning}</div>")
    return "<div class='contact'>" + "".join(rows) + "</div>"


# ---------- The page ----------
flow_bar(1)

if need_resume():
    resume_text = st.session_state["resume_text"]
    my_skills = sorted(find_skills(resume_text))
    suggestions = suggest_roles(resume_text, top_n=3)

    # Remember the 2 best roles, so the Search page can pick them for you
    st.session_state["suggested_roles"] = [s["role"] for s in suggestions[:2]]

    page_header(
        "Step 2 · Discover",
        "Your skill constellation",
        "Every star is a skill we found in your resume. The golden ones power your best-matching role.",
    )
    st.markdown(DISCOVER_CSS, unsafe_allow_html=True)

    # ---------- 3 quick numbers ----------
    best = suggestions[0]
    st.markdown(
        "<div class='stats'>"
        f"<div class='stat-card'><b>{len(resume_text.split())}</b><small>words read from {html.escape(st.session_state['file_name'])}</small></div>"
        f"<div class='stat-card'><b>{len(my_skills)}</b><small>skills found</small></div>"
        f"<div class='stat-card'><b>{best['score']}%</b><small>match with {html.escape(best['role'])}</small></div>"
        "</div>",
        unsafe_allow_html=True,
    )

    # ---------- The constellation ----------
    if my_skills:
        st.markdown(skill_constellation_svg(my_skills, bright_skills=set(best["have"])), unsafe_allow_html=True)
    else:
        st.warning("I couldn't find any skills from my list. Your resume may use different words.")

    # ---------- Roles that fit ----------
    st.markdown("<div class='section'>Roles that fit you</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-sub'>Green = skills you have. Gold = skills to learn next to grow into the role.</div>", unsafe_allow_html=True)
    cards = []
    for i, role in enumerate(suggestions):
        cards.append(role_card_html(role, best=(i == 0)))
    st.markdown("<div class='roles'>" + "".join(cards) + "</div>", unsafe_allow_html=True)

    # ---------- Contact check ----------
    st.markdown("<div class='section'>Check your contact details</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-sub'>One wrong digit means a recruiter can't reach you. Fix your resume if anything is off.</div>", unsafe_allow_html=True)
    _, contacts = hide_contacts(resume_text)
    if contacts:
        st.markdown(contact_html(contacts), unsafe_allow_html=True)
    else:
        st.warning("I couldn't find an email or phone number in your resume. Recruiters need these to contact you!")

    # ---------- Next step ----------
    st.write("")
    st.write("")
    back, gap, go = st.columns([1.3, 2, 1.5])
    with back:
        if st.button("Upload a different resume", width="stretch"):
            open_upload_dialog()
    with go:
        if st.button("Choose what to search →", type="primary", width="stretch"):
            st.switch_page("views/search.py")