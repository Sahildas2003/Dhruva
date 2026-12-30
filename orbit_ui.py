"""Shared visual components for Dhruva's signed-in workspaces."""
from html import escape
import base64
from functools import lru_cache
from pathlib import Path
import streamlit as st
from night import picture

CSS = """
<style>
.du-hero { position:relative; isolation:isolate; overflow:hidden; border-radius:26px; min-height:184px; padding:2.1rem clamp(1.3rem,3.6vw,3rem); margin:0 0 1.15rem; background:#111735 center 34% / cover; color:white; box-shadow:0 24px 48px -32px #312E81; }
.du-hero.du-tall { min-height:235px; padding-bottom:4.1rem; }
.du-hero-copy { position:relative; z-index:2; max-width:min(74%,680px); animation:du-enter .55s ease both; }
.du-hero h1 { color:#fff; font-family:Fraunces,Georgia,serif; font-weight:700; font-size:clamp(2rem,4.1vw,3.25rem); letter-spacing:-.035em; line-height:1.06; margin:0 0 .6rem; padding:0; }
.du-hero p { color:#e5e7ff; font-size:clamp(.96rem,1.55vw,1.12rem); line-height:1.6; margin:0; max-width:580px; }
/* Every workspace has its own astronomical scene and motion. */
.du-hero { background-position:center; }
.du-hero-copy { max-width:min(66%,640px); }
.du-hero.jobs { background-color:#061e25; min-height:260px; }
.du-hero.tracker { background-color:#141027; }
.du-hero.files { background-color:#201132; }
.du-hero.letters { background-color:#0c2237; }
.du-hero.recruiters { background-color:#071e2b; }
.du-hero::after { position:absolute; z-index:1; pointer-events:none; content:""; }
.du-hero.jobs::after { width:8px; height:8px; border-radius:50%; background:#dcfff6; right:25%; top:32%; box-shadow:0 0 24px 7px #5eead4aa, 64px 32px 12px 2px #f9dc9c88, -38px 60px 17px 2px #67e8f988; animation:du-starbirth 4s ease-in-out infinite alternate; }
.du-hero.tracker::after { right:8%; top:14%; width:38%; height:80%; background:linear-gradient(120deg,transparent 19%,#fef3c433 48%,transparent 72%); transform:skewX(-17deg); animation:du-galaxy-sweep 7s ease-in-out infinite; }
.du-hero.files::after { width:54%; height:3px; right:0; top:18%; background:linear-gradient(90deg,transparent,#c4b5fd,transparent); box-shadow:0 0 16px 1px #c4b5fd77; animation:du-archive-scan 6s ease-in-out infinite; }
.du-hero.letters::after { width:110px; height:2px; right:7%; top:32%; background:linear-gradient(90deg,transparent,#c7efff); box-shadow:0 0 10px #b6e7ff; transform:rotate(-26deg); animation:du-comet 7s ease-in-out infinite; }
.du-hero.recruiters::after { right:17%; top:27%; width:70px; height:70px; border-radius:50%; border:1px solid #99f6e4; animation:du-signal 3.5s ease-out infinite; }
@keyframes du-starbirth { from{opacity:.45;transform:scale(.8)} to{opacity:1;transform:scale(1.3)} }
@keyframes du-galaxy-sweep { 0%,100%{opacity:0;translate:25% 0} 50%{opacity:.7;translate:-10% 0} }
@keyframes du-archive-scan { 0%,100%{opacity:0;top:14%} 25%{opacity:.7} 80%{opacity:.35;top:85%} }
@keyframes du-comet { 0%,55%,100%{opacity:0;translate:20% 0} 65%{opacity:.9} 85%{opacity:0;translate:-85% 95%} }
@keyframes du-signal { from{transform:scale(.65);opacity:.9} to{transform:scale(2.5);opacity:0} }
/* Freshness is based only on a real publication timestamp. */
.fresh-badge { display:inline-flex; align-items:center; gap:.36rem; padding:.3rem .65rem; border:1px solid #6ee7b7; border-radius:999px; background:#ecfdf5; color:#065f46; font-size:.76rem; font-weight:750; white-space:nowrap; animation:du-fresh-pop .65s cubic-bezier(.17,.89,.45,1.35) both; }
.fresh-badge::before { content:""; width:7px; height:7px; border-radius:50%; background:#059669; box-shadow:0 0 0 0 #10b98155; animation:du-fresh-ring 2.5s ease-out infinite; }
@keyframes du-fresh-pop { 0%{transform:scale(.55);opacity:0} 75%{transform:scale(1.08);opacity:1} 100%{transform:scale(1);opacity:1} }
@keyframes du-fresh-ring { 0%{box-shadow:0 0 0 0 #10b98166} 75%,100%{box-shadow:0 0 0 8px #10b98100} }
@keyframes du-card-arrive { from{opacity:0; transform:translateY(12px) scale(.96)} 75%{transform:translateY(-2px) scale(1.015);opacity:1} to{transform:none;opacity:1} }
.du-stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(145px,1fr)); gap:.75rem; margin:.25rem 0 1.2rem; }
.du-stats.du-count-4 { grid-template-columns:repeat(4,minmax(0,1fr)); }
@media(max-width:1150px){.du-stats.du-count-4{grid-template-columns:repeat(2,minmax(0,1fr));}}
.du-stat { border:1px solid #e4e7f0; border-radius:18px; background:#fff; padding:1rem 1.15rem; min-height:92px; position:relative; overflow:hidden; animation:du-enter .4s ease both; animation-delay:calc(var(--i,0)*55ms); }

.du-stat strong { display:block; font-family:Fraunces,Georgia,serif; font-size:clamp(1.55rem,2.7vw,2.2rem); color:#312e81; line-height:1.1; font-variant-numeric:tabular-nums; }
.du-stat span { display:block; color:#53617b; font-size:.9rem; margin-top:.35rem; }
.du-panel { padding:1rem 1.2rem; border:1px solid #e4e7f0; background:white; border-radius:18px; margin-bottom:.7rem; }
.du-badge { display:inline-flex; align-items:center; gap:.35rem; color:#3730a3; background:#eef2ff; border:1px solid #e0e7ff; border-radius:999px; padding:.3rem .65rem; font-size:.78rem; font-weight:600; white-space:nowrap; }
.du-badge.ready { color:#047857; background:#ecfdf5; border-color:#bbf7d0; }
.du-badge.pending { color:#92400e; background:#fffbeb; border-color:#fde68a; }
.du-job-head { display:flex; gap:.8rem; align-items:center; flex-wrap:wrap; margin-bottom:.75rem; }
.du-job-head .lg { width:44px; height:44px; flex-shrink:0; }
.du-job-head b { display:block; font-size:1.05rem; color:#172039; overflow-wrap:anywhere; }
.du-job-head > div { flex:1; min-width:0; }
.du-job-head small { display:block; color:#64748b; margin-top:.2rem; overflow-wrap:anywhere; }
@keyframes du-enter { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }
@keyframes du-turn { to { transform:rotate(360deg); } }
@keyframes du-glow { from { opacity:.65; transform:scale(.9); } to { opacity:1; transform:scale(1.12); } }
@media(max-width:760px) { .du-hero-copy { max-width:100%; } .du-hero::after { opacity:.3; } .du-hero { min-height:auto; padding:1.6rem 1.25rem; } .du-hero.du-tall { padding-bottom:3.5rem; min-height:200px; } .du-stats { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media(prefers-reduced-motion:reduce) { .du-hero-copy,.du-stat,.du-hero::after,.fresh-badge,.fresh-badge::before { animation:none!important; } }
</style>
"""


def install():
    st.markdown(CSS, unsafe_allow_html=True)


@lru_cache(maxsize=8)
def art(scene):
    path = Path(__file__).resolve().parent / "assets" / f"cosmos-{scene}.jpg"
    if path.exists():
        return base64.b64encode(path.read_bytes()).decode()
    return picture()


def hero(title, description, scene, tall=False):
    """Distinct astronomical artwork and animation for each workspace."""
    background = f"linear-gradient(90deg,rgba(7,11,30,.94),rgba(7,11,30,.68) 56%,rgba(7,11,30,.12)),url(data:image/jpeg;base64,{art(scene)})"
    st.markdown(
        f"<div class='du-hero {escape(scene)}{' du-tall' if tall else ''}' style='background-image:{background}'>"
        f"<div class='du-hero-copy'><h1>{escape(title)}</h1><p>{escape(description)}</p></div></div>",
        unsafe_allow_html=True,
    )


def fresh_badge():
    return "<span class='fresh-badge'>Fresh · last 48h</span>"


def stats(items):
    """Actual counts or values, with a label for each."""
    if items:
        content = "".join(
            f"<div class='du-stat' style='--i:{i}'><strong>{escape(str(value))}</strong><span>{escape(label)}</span></div>"
            for i, (label, value) in enumerate(items)
        )
        st.markdown(f"<div class='du-stats du-count-{len(items)}'>{content}</div>", unsafe_allow_html=True)


def badge(text, state=""):
    return f"<span class='du-badge {escape(state)}'>{escape(text)}</span>"
