"""My Files: what belongs to each job. Resume, cover letter, recruiter email and the answers in the form."""
import html
import streamlit as st
from account import current_user, load_applications
from docx_export import letter_to_docx_bytes, resume_to_docx_bytes, safe_filename
from flow import FLOW_CSS
from kit import KIT_CSS, WORD_TYPE, email_box, filled_html, letter_box, number_for
from logos import logo, logo_css
from orbit_ui import badge, hero, install, stats

CSS = """
<style>
[class*="st-key-fi_row_"] { background: #FFFFFF; border: 1px solid #E2E6F0; border-radius: 22px; padding: 1.15rem 1.2rem; box-shadow:0 12px 24px -23px #312e81; transition:border-color .22s,box-shadow .22s; }
.fi-hero { background: #0B1030 center 30% / cover; color: white; border-radius: 24px; padding: 2rem; margin-bottom: 1rem; }
.fi-hero h1 { color: white; margin: 0 0 .35rem; }
.fi-hero p { color: #E0E7FF; margin: 0; }
[class*="st-key-fi_row_"] { animation: fi-in .32s ease-out both; }
[class*="st-key-fi_row_"]:hover { border-color:#a5b4fc; box-shadow:0 14px 28px -20px #4338ca; }
.fi-folder-tab { height:7px;width:65px;background:linear-gradient(90deg,#c4b5fd,#ddd6fe);border-radius:5px 5px 0 0;margin:-1.15rem 0 1rem; }
.fi-folder-tab.latest { background:linear-gradient(90deg,#7c3aed,#c084fc);width:92px;animation:du-card-arrive .55s ease both; }
.fi-latest { color:#6d28d9;font-size:.75rem;font-weight:650;margin-bottom:.4rem;display:inline-flex;align-items:center;gap:.25rem; }
.fi-latest::before { content:"✧";font-size:1rem;animation:du-starbirth 3s ease-in-out infinite alternate; }
.fi-progress i { animation:fi-fill .65s ease-out both; transform-origin:left; }
@keyframes fi-fill { from{transform:scaleX(0)} to{transform:scaleX(1)} }
@media(prefers-reduced-motion:reduce){.fi-latest::before,.fi-folder-tab.latest,.fi-progress i{animation:none!important;}}
.fi-meta { display:flex;justify-content:space-between;gap:.5rem;align-items:center;margin:.7rem 0 .35rem; } .fi-meta small { color:#64748b; }
.fi-progress { height:5px;background:#edf0f7;border-radius:6px;overflow:hidden;margin:.4rem 0 .65rem; } .fi-progress i { display:block;height:100%;background:linear-gradient(90deg,#4338ca,#818cf8);border-radius:6px; }
@keyframes fi-in { from { opacity: .4; transform: translateY(5px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { [class*="st-key-fi_row_"] { animation: none; } }
.fi { display: flex; align-items: center; gap: 0.8rem; } .fi .lg { width: 40px; height: 40px; } .fi div { min-width: 0; line-height: 1.4; } .fi b { color: #0F172A; } .fi small { display: block; color: #475569; overflow-wrap: anywhere; }
[class*="st-key-fi_row_"] [data-testid="stMarkdownContainer"] { margin-bottom: 0; }
@media (max-width: 1150px) { [class*="st-key-fi_row_"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap; row-gap: 0.5rem; } [class*="st-key-fi_row_"] [data-testid="stColumn"]:first-child { flex: 1 1 100%; min-width: 100%; } [class*="st-key-fi_row_"] [data-testid="stColumn"]:not(:first-child) { flex: 1 1 20%; min-width: 110px; } }
</style>
"""


@st.dialog("Your file", width="large")
def look(kit, part):
    number = number_for(kit["url"], user)
    st.markdown(f"**{html.escape(kit['company'])}** · {html.escape(kit['title'])}")
    if part == "Resume":
        st.download_button("Download", resume_to_docx_bytes(kit["resume"]), safe_filename(kit["company"], kit["title"]), WORD_TYPE, type="primary", key=f"fi_r_{number}")
        with st.container(height=460):
            st.text(kit["resume"])
    elif part == "Cover letter":
        st.download_button("Download", letter_to_docx_bytes(kit["letter"]), safe_filename(kit["company"], kit["title"], "Cover_Letter"), WORD_TYPE, type="primary", key=f"fi_l_{number}")
        letter_box(user, kit, number)
    elif part == "Recruiter":
        email_box(user, kit, number)
    else:
        st.markdown(filled_html(kit["sent_answers"]), unsafe_allow_html=True)


user = current_user()
kits = [kit for kit in load_applications(user) if kit["status"] != "Saved"]
st.markdown(FLOW_CSS + KIT_CSS + CSS + logo_css({kit["company"] for kit in kits}), unsafe_allow_html=True)
install()
hero("Your application archive", "Every tailored document and form answer, organized by job.", "files") 
if not kits:
    st.info("Nothing here yet. Files appear after you apply to a job.")
else:
    stats([("Application folders", len(kits)), ("Resumes", sum(bool(k.get("resume")) for k in kits)),
           ("Cover letters", sum(bool(k.get("letter")) for k in kits)), ("Form records", sum(bool(k.get("sent_answers")) for k in kits))])
    words = st.text_input("Search your files", placeholder="Find a company or job", key="fi_words").lower()
    shown = [kit for kit in kits if words in f"{kit['company']} {kit['title']}".lower()]
    if not shown:
        st.info("No application files match your search.")
    for start in range(0, len(shown), 2):
        columns = st.columns(2, gap="medium")
        for column, kit in zip(columns, shown[start:start+2]):
            number = number_for(kit["url"], user)
            ready = {"Resume": bool(kit.get("resume")), "Cover letter": bool(kit.get("letter")), "Recruiter": bool(kit.get("email")), "Form answers": bool(kit.get("sent_answers"))}
            count = sum(ready.values())
            latest = kit["url"] == kits[0]["url"]
            with column, st.container(key=f"fi_row_{number}"):
                st.markdown(f"<div class='fi-folder-tab{' latest' if latest else ''}' aria-hidden='true'></div>"
                            + ("<span class='fi-latest'>Latest updated folder</span>" if latest else "")
                            + f"<div class='fi'>{logo(kit['company'])}<div><b>{html.escape(kit['company'])}</b><small>{html.escape(kit['title'])}</small></div></div>"
                            f"<div class='fi-meta'>{badge(f'{count} of 4 available','ready' if count==4 else '')}<small>{html.escape(kit['status'])}</small></div>"
                            f"<div class='fi-progress'><i style='width:{count*25}%'></i></div>", unsafe_allow_html=True)
                for parts in (("Resume", "Cover letter"), ("Recruiter", "Form answers")):
                    action = st.columns(2)
                    for cell, part in zip(action, parts):
                        name = "Recruiter draft" if part == "Recruiter" else part
                        icon = {"Resume":"description", "Cover letter":"article", "Recruiter":"mail", "Form answers":"checklist"}[part]
                        with cell:
                            if st.button(name, icon=f":material/{icon}:", key=f"fi_{part}_{number}", width="stretch", disabled=not ready[part] and part!="Recruiter"):
                                look(kit, part)
