"""Company logos. Downloaded once from each company's own website icon, then kept on this computer."""
import base64
import html
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
import streamlit as st
from db import DB_PATH
from companies import COMPANIES

FOLDER = DB_PATH.parent / "logos"
KINDS = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpeg", b"\x00\x00\x01\x00": "x-icon"}

NUMBERS = {company["name"]: number for number, company in enumerate(COMPANIES)}
SITES = {company["name"]: company["site"] for company in COMPANIES}


def picture_kind(data):
    # Look at the first letters of the file, to be sure it really is a picture
    for start, kind in KINDS.items():
        if data.startswith(start):
            return kind
    return None


def get_logo(name):
    website = SITES.get(name)
    if not website:
        return None
    saved = FOLDER / f"{website}.img"
    if saved.exists():
        data = saved.read_bytes()
    else:
        try:
            answer = requests.get("https://www.google.com/s2/favicons", params={"domain": website, "sz": 128}, timeout=6)
        except requests.RequestException:
            return None
        data = answer.content
        if answer.status_code != 200 or len(data) > 300_000 or not picture_kind(data):
            return None
        FOLDER.mkdir(parents=True, exist_ok=True)
        saved.write_bytes(data)
    kind = picture_kind(data)
    return f"data:image/{kind};base64,{base64.b64encode(data).decode()}" if kind else None


@st.cache_data(ttl=3600, show_spinner=False)
def get_logos(names):
    with ThreadPoolExecutor(max_workers=16) as pool:
        return dict(zip(names, pool.map(get_logo, names)))


def logo_css(names):
    # Each picture is written once here, then used many times on the page by its class name
    pictures = get_logos(tuple(sorted(names)))
    rules = "".join(
        f".lg-{NUMBERS[name]}{{background-image:url({picture});color:transparent!important}}"
        for name, picture in pictures.items() if picture
    )
    return (
        "<style>.lg{display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;width:44px;height:44px;"
        "border-radius:24%;background:#FFFFFF center/100% no-repeat;color:#4338CA;font-style:normal;font-weight:700}"
        f"{rules}</style>"
    )


def logo(name, extra=""):
    # The logo, or the company's first letter when there's no picture
    number = NUMBERS.get(name, "none")
    return f"<i class='lg lg-{number} {extra}'>{html.escape(name[:1])}</i>"
