import html
from datetime import datetime, timezone, timedelta
import streamlit as st
from find import ago, is_fresh, when
from job_search import location_matches
from job_index import open_jobs
from logos import logo, logo_css
from upload_dialog import open_upload_dialog
from orbit_ui import fresh_badge, hero, install, stats

PAGE_SIZE = 24
QUICK = ["Engineer", "Data", "Machine Learning", "Product", "Design", "Security", "Intern", "New Grad"]
PLACES = ["Anywhere", "Remote", "New York", "San Francisco", "Seattle", "Boston", "Austin", "Chicago", "London", "India"]

JOBS_CSS = """
<style>
.jobs-top { border-radius: 30px; padding: 3.6rem 2rem 6.6rem; text-align: center; color: #FFFFFF; background: radial-gradient(circle at 50% -10%, #6366F1 0%, #312E81 40%, #17143A 90%); }
.jobs-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.2rem, 5vw, 3.6rem); font-weight: 700; line-height: 1.05; }
.jobs-p { color: #D6DAFE; font-size: 1.1rem; margin-top: 0.8rem; }
.st-key-jobs_search { position: relative; z-index: 2; background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 24px; padding: 1.3rem 1.5rem; margin: -3.65rem auto 1.5rem; width: 92%; box-shadow: 0 24px 50px -24px rgba(30, 27, 75, 0.4); }
.jobs-count { color: #475569; margin: 0.6rem 0 1rem; }
.jobs-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 1rem; }
.jobs-grid a, .jobs-grid a:hover { text-decoration: none; color: #0F172A; }
.job-card { display: flex; flex-direction: column; height: 100%; min-height: 200px; background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 20px; padding: 1.2rem; transition: transform 0.25s, box-shadow 0.25s, border-color 0.25s; }
.job-card { animation:du-enter .38s ease both; position:relative; overflow:hidden; }
.job-card:focus-within,.job-card:hover { transform: translateY(-4px); border-color: #A5B4FC; box-shadow: 0 18px 36px -18px rgba(30, 27, 75, 0.35); }
.job-co { display: flex; align-items: center; gap: 0.6rem; font-weight: 600; font-size: 0.95rem; }
.job-co .lg { width: 38px; height: 38px; border: 1px solid #E7E5DF; }
.job-name { font-weight: 700; font-size: 1.08rem; line-height: 1.35; margin: 0.9rem 0 0.4rem; overflow-wrap: anywhere; }
.job-where { color: #64748B; font-size: 0.9rem; margin-bottom: 1rem; }
.job-foot { margin-top: auto; display: flex; justify-content: space-between; font-size: 0.88rem; color: #64748B; }
.job-foot b { color: #4338CA; }
.job-foot span { background:#f1f5f9; padding:.25rem .6rem; border-radius:999px; } .job-foot b { align-self:center; }
.job-card:hover .job-foot b { text-decoration:underline; }
.job-card.fresh { border:2px solid #6ee7b7; background:linear-gradient(140deg,#edfcf7 0%,white 45%); box-shadow:0 10px 28px -18px #059669; animation:du-card-arrive .65s cubic-bezier(.17,.89,.45,1.15) both; } .job-card .fresh-badge { align-self:flex-start; margin:.65rem 0 -.4rem; }
@media(prefers-reduced-motion:reduce){.job-card { animation:none; transition:none; }}
</style>
"""


NEVER = datetime(2000, 1, 1, tzinfo=timezone.utc)


def all_open_jobs():
    # Every open job from every company, newest first
    jobs = []
    for company, found, error in open_jobs():
        for job in found or []:
            if job["title"] and str(job["url"]).startswith("https://"):
                jobs.append({"company": company["name"], "title": job["title"], "place": job["location"] or "", "url": job["url"], "date": when(job.get("posted")) or when(job["updated"]) or NEVER, "posted": job.get("posted"), "ago": ago(job)})
    jobs.sort(key=lambda job: job["date"], reverse=True)
    return jobs


def mix(jobs, most=1):
    # First screen: at most 1 job per company, so one big company doesn't fill the page
    seen, first, rest = {}, [], []
    for job in jobs:
        seen[job["company"]] = seen.get(job["company"], 0) + 1
        (first if seen[job["company"]] <= most else rest).append(job)
    return first + rest


def card(job):
    # Titles and places come from other websites, so html.escape() makes them safe to show
    return (
        f"<a href='{html.escape(job['url'], quote=True)}' target='_blank' rel='noopener noreferrer'><div class='job-card{' fresh' if is_fresh(job) else ''}'>"
        f"<div class='job-co'>{logo(job['company'])}{html.escape(job['company'])}</div>"
        + (fresh_badge() if is_fresh(job) else '') +
        f"<div class='job-name'>{html.escape(job['title'])}</div><div class='job-where'>{html.escape(job['place'])}</div>"
        f"<div class='job-foot'><span>{job['ago']}</span><b>View &amp; apply ↗</b></div></div></a>"
    )


def back_to_start():
    st.session_state["jobs_shown"] = PAGE_SIZE


# ---------- The page ----------
install()
st.markdown(JOBS_CSS, unsafe_allow_html=True)
hero("Find your next opportunity.", "Explore open roles directly from hiring companies. Search by title, company or location.", "jobs", tall=True)

with st.container(key="jobs_search"):
    a, b = st.columns([3, 1.2])
    with a:
        words = st.text_input("Job title or company", placeholder="Try: data scientist, or Spotify", key="jobs_words", on_change=back_to_start)
    with b:
        place = st.selectbox("Where", PLACES, key="jobs_place", on_change=back_to_start)
    quick = st.pills("Quick picks", QUICK, key="jobs_quick", label_visibility="collapsed", on_change=back_to_start)
    fresh_only = st.toggle("Fresh jobs only (last 48 hours)", key="jobs_fresh", on_change=back_to_start)

with st.spinner("Asking every company for its open jobs. The first time can take up to a minute."):
    jobs = all_open_jobs()

if not jobs:
    st.warning("We couldn't reach the job boards. Please check your internet and refresh the page.")
else:
    wanted = f"{words} {quick or ''}".lower().split()
    picked = [
        job for job in jobs
        if all(word in f"{job['title']} {job['company']}".lower() for word in wanted)
        and (place == "Anywhere" or location_matches(job["place"], place))
        and (not fresh_only or is_fresh(job))
    ]
    fresh = [job for job in picked if is_fresh(job)]
    older = [job for job in picked if not is_fresh(job)]
    picked = mix(fresh) + mix(older) if not wanted and place == "Anywhere" else fresh + older
    shown = st.session_state.get("jobs_shown", PAGE_SIZE)
    stats([("Matching open jobs", f"{len(picked):,}"), ("Companies hiring", f"{len({job['company'] for job in picked}):,}"),
           ("Fresh in the last 48 hours", f"{len(fresh):,}")])

    left, right = st.columns([2, 1], vertical_alignment="center")
    with left:
        st.markdown(f"<div class='jobs-count'><b>Fresh opportunities first</b></div>", unsafe_allow_html=True)
    with right:
        if st.button("Which ones fit me?", type="primary", width="stretch", key="jobs_fit"):
            open_upload_dialog()

    if picked:
        st.markdown(logo_css({job["company"] for job in picked[:shown]}) + "<div class='jobs-grid'>" + "".join(card(job) for job in picked[:shown]) + "</div>", unsafe_allow_html=True)
        if len(picked) > shown:
            st.write("")
            _, middle, _ = st.columns([1, 1, 1])
            with middle:
                if st.button("Show more jobs", width="stretch", key="jobs_more"):
                    st.session_state["jobs_shown"] = shown + PAGE_SIZE
                    st.rerun()
    else:
        st.info("No open jobs match that. Try fewer words, or choose Anywhere.")
