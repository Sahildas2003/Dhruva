import html
import streamlit as st
from flow import flow_bar, page_header, need_resume
from roles import ROLES
from skills import match_resume_to_job
from levels import check_level_fit
from job_search import US_STATES, search_jobs
from job_index import open_jobs
from find import DATES, KINDS, WORKPLACES, kind_of, workplace_of

LEVEL_CHOICES = {
    "Student (I want an internship)": "student",
    "New grad (0-1 years)": "new_grad",
    "Junior (1-3 years)": "junior",
    "Mid-level (3-5 years)": "mid",
    "Senior (5+ years)": "senior",
}
FIT_ORDER = {"good": 0, "stretch": 1, "not a fit": 2}
PLACES = ["Remote", "New York", "New Jersey", "San Francisco", "Seattle", "Boston", "Austin", "Chicago"]

SEARCH_CSS = """
<style>
.card-title { font-weight: 700; font-size: 1.15rem; color: #0F172A; margin-bottom: 0.1rem; }
.card-sub { color: #475569; font-size: 0.92rem; margin-bottom: 0.6rem; }
.summary { background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 16px; padding: 1rem 1.2rem; color: #312E81; margin: 1.2rem 0; line-height: 1.6; }
</style>
"""


@st.cache_data(ttl=3600, show_spinner=False)
def cached_search(title_words, locations, max_age, kinds, workplaces):
    def matches_preferences(job):
        return ((not kinds or kind_of(job) in kinds)
                and (not workplaces or workplace_of(job) in workplaces))

    return search_jobs(title_words, locations=locations, max_per_company=5, max_results=150,
                       answers=open_jobs(), max_age=max_age, job_filter=matches_preferences)


def card_title(icon, title, sub):
    st.markdown(f"<div class='card-title'>{icon} {title}</div><div class='card-sub'>{sub}</div>", unsafe_allow_html=True)


def run_search(resume_text, chosen_roles, extra_titles, level_label, locations, max_age, kinds, workplaces):
    # Turn role names into title words, add the typed titles, search all boards, then score every job
    title_words = []
    for role in chosen_roles:
        title_words.extend(ROLES[role]["search_words"])
    title_words.extend(extra_titles)

    jobs, problems = cached_search(tuple(title_words), tuple(locations), max_age, tuple(kinds), tuple(workplaces))

    results = []
    for job in jobs:
        match = match_resume_to_job(resume_text, job["description"])
        level, fit, reason = check_level_fit(job, LEVEL_CHOICES[level_label])
        results.append({"job": job, "match": match, "level": level, "fit": fit, "reason": reason})

    # Sort: fit first, then trustworthy scores before low-confidence ones, then highest match
    results.sort(key=lambda r: (FIT_ORDER[r["fit"]], r["match"]["confidence"] == "low", -r["match"]["match_percent"]))
    return results, problems


# ---------- The page ----------
flow_bar(2)

if need_resume():
    page_header(
        "Step 3 · Search",
        "Where should we look?",
        "Tap to choose. We'll look through the open jobs at hundreds of tech companies.",
    )
    st.markdown(SEARCH_CSS, unsafe_allow_html=True)

    # What did they pick last time? (so coming back keeps their choices)
    last = st.session_state.get("last_search", {})

    # ---------- Card 1: roles ----------
    with st.container(border=True):
        card_title("🎯", "Which roles?", "We picked your best matches from the Discover step. Tap to add or remove.")
        chosen_roles = st.pills(
            "Roles",
            list(ROLES.keys()),
            selection_mode="multi",
            default=last.get("roles", st.session_state.get("suggested_roles", [])),
            label_visibility="collapsed",
        )
        extra_roles = st.text_input(
            "Other job titles",
            value=last.get("extra_roles", ""),
            placeholder="Not in the list? Type titles, e.g. Computer Vision Engineer, Research Scientist",
            label_visibility="collapsed",
        )

    left, right = st.columns(2)

    # ---------- Card 2: experience ----------
    with left:
        with st.container(border=True):
            card_title("🎓", "Your experience", "We use this to rate each job as a great fit, a stretch, or not yet.")
            level_label = st.pills(
                "Experience",
                list(LEVEL_CHOICES.keys()),
                selection_mode="single",
                default=last.get("level", "New grad (0-1 years)"),
                label_visibility="collapsed",
            )

    # ---------- Card 3: places ----------
    with right:
        with st.container(border=True):
            card_title("📍", "Where?", "Pick places, and type any other cities below.")
            picked_places = st.pills(
                "Places",
                PLACES,
                selection_mode="multi",
                default=last.get("places", ["Remote", "New York", "New Jersey"]),
                label_visibility="collapsed",
            )
            extra = st.text_input(
                "Other cities",
                value=last.get("extra", ""),
                placeholder="Wilmington, Philadelphia",
                label_visibility="collapsed",
            )
            st.caption("💡 'Remote' shows US-friendly remote jobs only. Leave everything empty to search anywhere.")

    # All places together: the tapped ones + the typed ones
    regions = st.multiselect("U.S. states", list(US_STATES), default=last.get("regions", []))
    kinds = st.multiselect("Job type", KINDS, default=last.get("kinds", []))
    workplaces = st.multiselect("Workplace", WORKPLACES, default=last.get("workplaces", []))
    date_filter = st.selectbox("Date posted", list(DATES), index=list(DATES).index(last.get("date", "Past month")))
    locations = list(dict.fromkeys([*picked_places, *regions]))
    for place in extra.split(","):
        if place.strip():
            name = place.strip()
            name = {"taxes": "Texas", "texas": "Texas", "delaware": "Delaware"}.get(name.casefold(), name)
            if name.casefold() not in {existing.casefold() for existing in locations}:
                locations.append(name)

    # Typed job titles: cut at commas, trim spaces, make lowercase
    extra_titles = []
    for title in extra_roles.split(","):
        if title.strip():
            extra_titles.append(title.strip().lower())

    # ---------- A friendly summary of the search ----------
    all_role_names = list(chosen_roles) + [html.escape(t.strip()) for t in extra_roles.split(",") if t.strip()]
    roles_text = ", ".join(all_role_names) if all_role_names else "no roles yet"
    places_text = ", ".join(html.escape(p) for p in locations) if locations else "anywhere"
    st.markdown(
        f"<div class='summary'>🔭 We'll look for <b>{roles_text}</b> jobs "
        f"for a <b>{html.escape(level_label or 'not chosen yet')}</b> candidate, in <b>{places_text}</b>.</div>",
        unsafe_allow_html=True,
    )

    # ---------- Buttons ----------
    back, gap, go = st.columns([1.3, 2, 1.5])
    with back:
        if st.button("← Back to my constellation", width="stretch"):
            st.switch_page("views/discover.py")
    with go:
        clicked = st.button("Search all companies →", type="primary", width="stretch")

    if clicked:
        if not chosen_roles and not extra_titles:
            st.warning("Please choose at least one role, or type a job title.")
        elif not level_label:
            st.warning("Please choose your experience level.")
        else:
            st.session_state["last_search"] = {
                "roles": chosen_roles, "extra_roles": extra_roles,
                "level": level_label, "places": picked_places, "extra": extra, "date": date_filter, "regions": regions, "kinds": kinds, "workplaces": workplaces,
            }
            with st.spinner("Looking through every company's open jobs. The first search can take up to a minute."):
                results, problems = run_search(
                    st.session_state["resume_text"], chosen_roles, extra_titles, level_label, locations, DATES[date_filter], kinds, workplaces
                )
            st.session_state["results"] = results
            st.session_state["problems"] = problems
            st.session_state["show_n"] = 10
            st.switch_page("views/matches.py")