"""Job Tracker: only the jobs you applied to, and where each one stands. The documents are on the My Files page."""
import html
from datetime import date, timedelta
import streamlit as st
import mailer
from account import current_user, delete_application, load_applications
from flow import FLOW_CSS, page_header
from kit import KIT_CSS, nice_date, number_for, repair_box, today, unsend
from logos import logo, logo_css
from orbit_ui import badge, hero, install

# What the person reads -> the word in the database
STATUS = {"Applied": "Applied", "Interview": "Interview", "Selected": "Offer", "Rejected": "Closed"}
WORD = {saved: shown for shown, saved in STATUS.items()}
CSS = """
<style>
.tr-top { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.8rem; margin: 0.4rem 0 1rem; } .tr-top div { animation:du-enter .5s ease both; border-radius: 18px; padding: 0.9rem 1.1rem; font-weight: 600; } .tr-top b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: 2rem; line-height: 1.1; }
.tr-Applied { background: #E0F2FE; color: #075985; } .tr-Interview { background: #FEF3C7; color: #92400E; } .tr-Selected { background: #D1FAE5; color: #065F46; } .tr-Rejected { background: #FFE4E1; color: #9F2A20; }
[class*="st-key-tr_row_"] { transition:box-shadow .22s,border-color .22s; animation:du-enter .3s ease both; background: #FFFFFF; border: 1px solid #E2E6F0; border-radius: 16px; padding: 0.8rem 1rem; }
[class*="st-key-tr_row_"]:hover { border-color:#a5b4fc; box-shadow:0 10px 22px -18px #4338ca; }
.tr-chart { border:1px solid #e4e7f0; background:white; border-radius:22px; padding:1.15rem 1.4rem; margin:0 0 1rem; }
.tr-chart-head { display:flex; align-items:center; justify-content:space-between; gap:.8rem; color:#475569; }
.tr-chart-head b { font-size:1.05rem; color:#172039; }
.tr-chart-bars { display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:clamp(.25rem,1.3vw,1.15rem); margin-top:.75rem; }
.tr-chart-day { display:flex; flex-direction:column; align-items:center; gap:.38rem; color:#64748b; font-size:.75rem; }
.tr-chart-track { height:70px; width:min(100%,48px); border-radius:9px; background:#f2f4fa; display:flex; align-items:flex-end; overflow:hidden; }
.tr-chart-fill { position:relative; width:100%; border-radius:8px; background:linear-gradient(#818cf8,#4338ca); height:var(--h); animation:tr-grow .65s ease-out both; transform-origin:bottom; }
.tr-chart-fill.has-activity::before { position:absolute;content:"✦";color:#fff;top:1px;font-size:.75rem;left:50%;transform:translateX(-50%);filter:drop-shadow(0 0 4px #c7d2fe); }
.tr-latest-mark { display:inline-flex; align-items:center; gap:.35rem; color:#4338ca; background:#eef2ff;border-radius:999px;padding:.25rem .55rem;font-size:.75rem;font-weight:600; margin-top:.45rem; }
.tr-latest-mark::before { content:"✦"; color:#6366f1; animation:du-starbirth 3s ease-in-out infinite alternate; }
[class*="st-key-tr_latest_"] { background:linear-gradient(115deg,#f5f3ff,#fff 65%);border:1px solid #c4b5fd;border-radius:19px;padding:.9rem 1rem;animation:du-card-arrive .6s ease both; }
@media(prefers-reduced-motion:reduce){.tr-latest-mark::before,[class*="st-key-tr_latest_"]{animation:none!important;}}
.tr-chart-day strong { font-size:.84rem; color:#4338ca; }
@keyframes tr-grow { from { transform:scaleY(0); } to { transform:scaleY(1); } }
@media(prefers-reduced-motion:reduce){.tr-chart-fill,.tr-top div,[class*="st-key-tr_row_"]{animation:none!important;transition:none;}}
.tr-job { display: flex; align-items: center; gap: 0.9rem; } .tr-job .lg { width: 44px; height: 44px; } .tr-job div { min-width: 0; line-height: 1.4; } .tr-job b { color: #0F172A; overflow-wrap: anywhere; } .tr-job small { display: block; color: #475569; font-size: 0.92rem; } .tr-job small.day { color: #64748B; font-size: 0.85rem; }
[class*="st-key-st_Applied_"] button:is([aria-checked="true"], [aria-pressed="true"], [data-selected], [data-testid="stBaseButton-pillsActive"]) { background: #E0F2FE; border-color: #7DD3FC; color: #075985; }
[class*="st-key-st_Interview_"] button:is([aria-checked="true"], [aria-pressed="true"], [data-selected], [data-testid="stBaseButton-pillsActive"]) { background: #FEF3C7; border-color: #FCD34D; color: #92400E; }
[class*="st-key-st_Selected_"] button:is([aria-checked="true"], [aria-pressed="true"], [data-selected], [data-testid="stBaseButton-pillsActive"]) { background: #D1FAE5; border-color: #6EE7B7; color: #065F46; }
[class*="st-key-st_Rejected_"] button:is([aria-checked="true"], [aria-pressed="true"], [data-selected], [data-testid="stBaseButton-pillsActive"]) { background: #FFE4E1; border-color: #FCA5A5; color: #9F2A20; }
[class*="st-key-tr_row_"] [data-testid="stMarkdownContainer"] { margin-bottom: 0; }
@media (max-width: 1150px) { [class*="st-key-tr_row_"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap; row-gap: 0.5rem; } [class*="st-key-tr_row_"] [data-testid="stColumn"]:first-child { flex: 1 1 100%; min-width: 100%; } [class*="st-key-tr_row_"] [data-testid="stColumn"]:nth-child(2) { flex: 1 1 75%; min-width: 300px; } [class*="st-key-tr_row_"] [data-testid="stColumn"]:nth-child(3) { flex: 0 0 auto; min-width: 48px; width: 48px; } }
@media (max-width: 760px) { .tr-top { grid-template-columns: repeat(2, 1fr); } }
</style>
"""


def ago(day):
    days = (date.fromisoformat(today()) - date.fromisoformat(day)).days
    return "today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago"


def activity_chart(kits):
    last = date.fromisoformat(today())
    days = [last - timedelta(days=offset) for offset in range(6, -1, -1)]
    counts = {day.isoformat(): 0 for day in days}
    for kit in kits:
        applied = kit["dates"].get("Applied")
        if applied in counts:
            counts[applied] += 1
    highest = max(1, *counts.values())
    bars = []
    for day in days:
        count = counts[day.isoformat()]
        bars.append(f"<div class='tr-chart-day'><strong>{count}</strong><div class='tr-chart-track'>"
                    f"<div class='tr-chart-fill{' has-activity' if count else ''}' style='--h:{100*count/highest:.0f}%'></div></div><span>{day.strftime('%a')}</span></div>")
    st.markdown("<div class='tr-chart'><div class='tr-chart-head'><b>Application activity</b>"
                f"<span>{sum(counts.values())} applications · last 7 days</span></div><div class='tr-chart-bars'>"
                + "".join(bars) + "</div></div>", unsafe_allow_html=True)


user = current_user()
kits = load_applications(user)
sent = [kit for kit in kits if kit["status"] in WORD]
sent.sort(key=lambda kit: kit["dates"].get("Applied") or kit["dates"][kit["status"]], reverse=True)
st.markdown(FLOW_CSS + KIT_CSS + CSS + logo_css({kit["company"] for kit in sent}), unsafe_allow_html=True)
install()
hero("Your application journey", "See where your applications stand and track your progress over time.", "tracker")

repair_box(user)
going = len([kit for kit in kits if kit["status"] == "Ready"])
if not sent:
    with st.container(border=True):
        st.markdown("**No applications yet.** Pick jobs in Auto Apply and press Apply. They appear here when they are sent.")
        st.page_link("views/apply.py", label="Open Auto Apply", icon=":material/send:")
else:
    st.caption("New applications appear after submission. Interview, offer, and rejection updates will require a connected mailbox.")
    counts = {word: sum(kit["status"] == saved for kit in sent) for word, saved in STATUS.items()}
    st.markdown("<div class='tr-top'>" + "".join(f"<div class='tr-{word}'><b>{number}</b>{word}</div>" for word, number in counts.items()) + "</div>", unsafe_allow_html=True)
    activity_chart(sent)
    show = st.pills("Show", ["All"] + list(STATUS), default="All", label_visibility="collapsed", key="tr_show") or "All"
    with st.container(horizontal=True, vertical_alignment="center"):
        words = st.text_input("Find", placeholder="Find a company or job", label_visibility="collapsed", key="tr_words", width="stretch").lower()
        if st.button("Email me this list", icon=":material/mail:", key="tr_mail"):
            rows = [(kit["company"], kit["title"], kit["place"], WORD[kit["status"]], nice_date(kit["dates"].get("Applied") or kit["dates"][kit["status"]])) for kit in sent]
            with st.spinner("Sending"):
                wrong = mailer.send_list(user, rows)
            st.toast(wrong or "Sent. Look in your inbox.")
    shown = [kit for kit in sent if show in ("All", WORD[kit["status"]]) and words in f"{kit['company']} {kit['title']}".lower()]
    for kit in shown:
        number, word = number_for(kit["url"], user), WORD[kit["status"]]
        latest = kit["url"] == sent[0]["url"]
        with st.container(key=f"tr_latest_{number}" if latest else f"tr_row_{number}"):
            left, middle, right = st.columns([2.1, 2, 0.3], vertical_alignment="center")
            day = kit["dates"].get("Applied") or kit["dates"][kit["status"]]
            left.markdown(f"<div class='tr-job'>{logo(kit['company'])}<div><b>{html.escape(kit['title'])}</b><small>{html.escape(kit['company'])} · {html.escape(kit['place'] or 'Place not listed')}</small><small class='day'>Applied {ago(day)}</small></div></div>", unsafe_allow_html=True)
            middle.markdown(badge(word, "ready" if word in ("Applied", "Selected") else "pending" if word == "Interview" else "") + ("<br><span class='tr-latest-mark'>Latest application</span>" if latest else ""), unsafe_allow_html=True)
            with right.popover("", icon=":material/more_vert:"):
                if kit.get("proof"):
                    st.caption("The employer’s application page showed a confirmation.")
                elif kit.get("by_hand"):
                    st.caption("Marked as sent by you.")
                else:
                    st.caption("No submission confirmation saved. Check your email or the employer’s site.")
                st.link_button("Job post", kit["url"], width="stretch")
                if kit["status"] == "Applied" and not kit.get("proof") and st.button("This was not sent", key=f"tr_un_{number}", width="stretch"):
                    unsend(user, kit)
                    st.switch_page("views/apply.py")
                if st.button("Remove", key=f"tr_del_{number}", width="stretch"):
                    delete_application(user, kit["url"])
                    st.rerun()
    if not shown:
        st.info("No jobs match that.")
if going:
    st.page_link("views/apply.py", label=f"{going} not sent yet. See them in Auto Apply", icon=":material/arrow_forward:")
