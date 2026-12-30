import time
import threading
import streamlit as st
from job_search import ask_every_company

KEEP_SECONDS = 3600


@st.cache_resource
def shelf():
    # One shared shelf for all visitors, so 100 people searching doesn't mean asking every company 100 times
    return {"answers": None, "time": 0, "lock": threading.Lock()}


def open_jobs():
    # Every open job from every company. Asked again once an hour
    box = shelf()
    with box["lock"]:
        if box["answers"] is None or time.time() - box["time"] > KEEP_SECONDS:
            fresh = ask_every_company()
            if not any(jobs for _, jobs, _ in fresh):
                return fresh        # no internet: don't keep an empty shelf
            box["answers"], box["time"] = fresh, time.time()
        return box["answers"]
