"""Configure a daily Auto Apply schedule and view actual application progress."""
from datetime import date, datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo, available_timezones

import streamlit as st
import find
import sender
import scheduler
from account import current_user, load_answers, load_applications, load_profile
from job_search import US_STATES
from kit import number_for
from roles import ROLES, suggest_roles
from resume_parts import join_resume
from form_answers import posting_key
from orbit_ui import install, stats
import schedule_ui as ui

user = current_user()
install()
saved = scheduler.load_schedule(user)
filters = saved.get("filters", {})
answers = load_answers(user)
profile = load_profile(user)
resume = join_resume(profile) if profile else ""
zone_default = saved.get("zone") or st.context.timezone or "UTC"
zones = sorted(available_timezones())
if zone_default not in zones:
    zone_default = "UTC"
today = datetime.now(ZoneInfo(zone_default)).date()
reason = sender.why_not()
runs = scheduler.runs_for(user)
pending = sum(
    (sender.progress(number_for(kit["url"], user)) or {}).get("state") in sender.NEEDS_YOU
    for kit in load_applications(user) if kit.get("scheduled_day") and kit["status"] == "Ready"
)
ui.hero(saved, zone_default)
ui.overview(saved, len(runs), pending)
ui.flow()

if reason:
    st.warning("Scheduled sending is available with the local application helper or an enabled hosted worker.")
elif sender.hosted():
    st.caption("Your scheduled applications run in the hosted worker, even when your browser is closed.")
else:
    st.caption("Runs even with Safari closed. Keep this Mac awake, powered and connected to the internet.")

if pending and st.button(f"Resolve {pending} pending applications", icon=":material/notifications_active:", type="primary", key="sc_pending"):
    st.switch_page("views/notifications.py")

st.markdown("## Plan your daily search")
with st.container(key="sc_roles", border=True):
    ui.title("✦", "Which job roles?")
    recommended = [role["role"] for role in suggest_roles(resume, top_n=3) if role["have"]] if resume else []
    last_search = st.session_state.get("last_search", {})
    defaults = saved.get("roles", last_search.get("roles", recommended)) if not saved or "roles" in saved else []
    if recommended:
        st.caption("Recommended from your resume · " + " · ".join(recommended))
    roles = st.pills("Job roles", list(ROLES), selection_mode="multi",
                     default=[role for role in defaults if role in ROLES], key="sc_roles_list")
    other_titles = st.text_input("Other job titles (optional)", saved.get("other_titles", filters.get("words", "")),
                                 placeholder="Research Scientist, Applied Scientist", key="sc_other_titles")
    st.caption("Choose multiple roles. Leave them all empty to let Dhruva match your resume automatically.")

time_col, preferences_col = st.columns([1, 1], gap="medium")
with time_col:
    with st.container(key="sc_time", border=True):
        ui.title("◷", "When to apply")
        zone = st.selectbox("Time zone", zones, index=zones.index(zone_default), key="sc_zone")
        left, right = st.columns(2)
        first = left.date_input("Start date", date.fromisoformat(saved.get("first", today.isoformat())), key="sc_first")
        last = right.date_input("End date", date.fromisoformat(saved.get("last", (today + timedelta(days=7)).isoformat())), key="sc_last")
        start = left.time_input("Start applying at", time.fromisoformat(saved.get("start", "07:00")), step=900, format="12h", key="sc_start")
        end = right.time_input("Stop applying at", time.fromisoformat(saved.get("end", "09:00")), step=900, format="12h", key="sc_end")
        ui.window(start, end)
        st.markdown("**Jobs per day**")
        if "sc_count" not in st.session_state:
            st.session_state["sc_count"] = saved.get("count", 10)
        with st.container(key="sc_presets", horizontal=True):
            for choice in (5, 10, 15, 20, 30, 50):
                st.button(str(choice), key=f"sc_preset_{choice}",
                          type="primary" if st.session_state["sc_count"] == choice else "secondary",
                          on_click=lambda count=choice: st.session_state.__setitem__("sc_count", count))
        count = st.number_input("Maximum jobs per day", min_value=1, max_value=50, step=1, key="sc_count")
        st.caption("Dhruva applies one job at a time. A job that needs your answer waits for you while the next one starts.")

with preferences_col:
    with st.container(key="sc_preferences", border=True):
        ui.title("✦", "Find your best matches")
        types = st.multiselect("Job types", find.KINDS, default=[x for x in filters.get("types", answers.get("job_types", [])) if x in find.KINDS], key="sc_types")
        places = st.multiselect("Workplace", find.WORKPLACES, default=[x for x in filters.get("places", [("On site" if v == "In person" else v) for v in answers.get("work_styles", [])]) if x in find.WORKPLACES], key="sc_places")
        regions = st.multiselect("US states", list(US_STATES), default=[x for x in filters.get("regions", []) if x in US_STATES], key="sc_regions")
        cities = st.text_input("Cities (optional)", ", ".join(x for x in filters.get("regions", []) if x not in US_STATES), placeholder="Philadelphia, Jersey City", key="sc_cities")
        periods = list(find.DATES)
        recent = st.selectbox("Posted within", periods, index=periods.index(filters.get("date", "Past 2 days")), key="sc_recent")


title_words = list(dict.fromkeys([word for role in roles for word in ROLES[role]["search_words"]]
                                 + [word.strip().lower() for word in other_titles.split(",") if word.strip()]))
search_filters = dict(words="", titles=title_words, country="United States", types=types,
                      regions=regions + [v.strip() for v in cities.split(",") if v.strip()],
                      places=places, levels=[], date=recent, companies=[], sites=[], years=None, without="")


@st.cache_data(ttl=300, show_spinner=False, max_entries=64)
def preview_matches(resume, experience, search_filters, excluded, count):
    return scheduler.matching_jobs(resume, experience, search_filters, set(excluded), count)


with st.container(key="sc_matches", border=True):
    ui.title("⌕", "Your current job matches")
    if not resume:
        st.info("Upload your resume to see suitable jobs.")
    else:
        excluded = tuple(sorted(posting_key(kit) for kit in load_applications(user)))
        try:
            with st.spinner("Comparing current job openings with your resume…"):
                suitable, reviewed, total = preview_matches(resume, {"years": answers.get("years")}, search_filters, excluded, count)
            ui.matches(suitable, reviewed, total, count)
            if not suitable:
                st.caption("No suitable, previously unapplied jobs were found in this preview. Try additional roles or a wider posting date.")
            st.caption("Dhruva searches all matching openings at your scheduled time. Great fits come first, followed by relevant stretch roles.")
        except Exception:
            st.warning("Couldn't refresh the matches right now. Your schedule settings are still available.")

with st.container(key="sc_confirm", border=True):
    ui.title("↗", "Ready for the next opportunity?")
    days = max(0, (last - first).days + 1)
    st.markdown(f"**Up to {count} jobs a day · {days} day{'s' if days != 1 else ''} · {ui.clock_label(start)}–{ui.clock_label(end)}**")
    st.caption(f"Maximum of {count * days:,} applications across your selected date range, subject to job suitability and verification.")
    consent = st.checkbox("I authorize Dhruva to automatically tailor and send applications matching this schedule using my accurate profile and resume.", key="sc_consent")
    submit = st.button("Enable daily Auto Apply", icon=":material/rocket_launch:", type="primary", width="stretch", disabled=bool(reason), key="sc_enable")
    if submit:
        if first > last or last < datetime.now(ZoneInfo(zone)).date() or start >= end:
            st.error("Choose valid dates and an end time after the start time on the same day.")
        elif not consent or not load_profile(user):
            st.error("Upload your resume and confirm the automatic sending permission.")
        else:
            config = dict(enabled=True, authorized=True, id=uuid4().hex, first=first.isoformat(), last=last.isoformat(),
                          start=start.isoformat(), end=end.isoformat(), zone=zone, count=int(count),
                          roles=roles, other_titles=other_titles, filters=search_filters)
            scheduler.save_schedule(user, config)
            scheduler.start_runner()
            st.session_state["sc_just_saved"] = True
            st.rerun()
    if st.session_state.pop("sc_just_saved", False):
        st.success("Your daily schedule is enabled.")
        st.toast("Scheduled Apply is ready for its next application window.", icon="🚀")

if saved:
    active = saved.get("enabled")
    st.markdown("**Schedule enabled**" if active else "**Schedule paused**")
    st.caption(f"{saved['count']} jobs daily · {ui.clock_label(time.fromisoformat(saved['start']))}–{ui.clock_label(time.fromisoformat(saved['end']))} · {saved['zone']} · {saved['first']} to {saved['last']}")
    if active and not reason:
        scheduler.start_runner()
        if st.button("Pause schedule", icon=":material/pause:"):
            scheduler.save_schedule(user, {**saved, "enabled": False})
            st.rerun()


@st.fragment(run_every=15)
def history():
    st.subheader("Application history")
    kits = {kit["url"]: kit for kit in load_applications(user)}
    runs = scheduler.runs_for(user)
    if not runs:
        ui.empty()
        return
    for day, run in runs:
        sent = pending = working = failed = 0
        for job in run.get("jobs", []):
            kit = kits.get(job["url"], {})
            now = sender.progress(job["number"]) or {}
            state = now.get("state")
            if kit.get("status") in ("Applied", "Interview", "Offer", "Closed") or state == "sent":
                sent += 1
            elif state in sender.NEEDS_YOU:
                pending += 1
            elif state in ("waiting", "filling"):
                working += 1
            else:
                failed += 1
        with st.container(border=True):
            st.markdown(f"**{day} · {run['state']}**")
            if "candidates" in run:
                st.caption(f"{run['candidates']} matching openings · {run['reviewed']} reviewed · {run['eligible']} suitable")
            if not run.get("jobs") and run.get("retry_after") and run["state"].startswith(("No eligible", "Stopped")):
                st.caption("Dhruva will retry during your active application window.")
            if run.get("plan"):
                st.caption(f"{len(run['plan'])} jobs waiting in line. The next starts after the current application is sent or stopped.")
            stats([("Target", run["target"]), ("Sent", sent), ("Needs you", pending), ("In progress", working), ("Paused or failed", failed)])
            ui.progress((sent, pending, working, failed), run["target"])
            if pending:
                st.markdown(f'<div class="sc-pending"><b>{pending} application(s) need your attention.</b></div>', unsafe_allow_html=True)
                if st.button("Answer pending questions in Dhruva", key=f"scheduled_questions_{day}"):
                    st.switch_page("views/notifications.py")
            with st.expander("Jobs selected for this run"):
                for job in run.get("jobs", []):
                    st.text(f"{job['company']} · {job['title']}")
history()
