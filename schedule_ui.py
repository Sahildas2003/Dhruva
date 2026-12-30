"""Visual presentation of the Scheduled Apply workspace."""
from datetime import datetime, time, timedelta
from html import escape
from zoneinfo import ZoneInfo

import streamlit as st
from orbit_ui import art

CSS = """
<style>
.sc-hero { isolation:isolate; position:relative; overflow:hidden; min-height:310px; border-radius:28px; padding:2.2rem 2rem 1.6rem; color:#fff; background:#101a39; box-shadow:0 22px 42px -27px #1e255b9e; }
.sc-scene { position:absolute; inset:0; z-index:-2; background-size:cover; background-position:center 34%; animation:sc-reveal 1.1s cubic-bezier(.18,.81,.26,1) both; }
.sc-hero:after { content:""; position:absolute; inset:0; z-index:-1; background:linear-gradient(90deg,#080e25f2 0%,#080e25c9 32%,#080e2555 62%,transparent 100%),linear-gradient(0deg,#0c10267d,transparent 45%); }
.sc-content { max-width:65%; position:relative; animation:sc-content .7s .13s both; }
.sc-hero h1 { color:#fff!important; font-family:Fraunces,Georgia,serif; font-size:clamp(2.3rem,4.6vw,3.6rem); line-height:1.02; letter-spacing:-.035em; margin:.65rem 0 .75rem; padding:0; }
.sc-hero p { color:#e0e7ff; font-size:1.04rem; line-height:1.55; margin:0; max-width:425px; }
.sc-tag { display:inline-flex; align-items:center; gap:8px; font-size:.79rem; font-weight:700; border:1px solid #c3c6f059; border-radius:999px; background:#202b4f85; padding:.38rem .7rem; color:#e5e7ff; }
.sc-dot { height:8px; width:8px; border-radius:50%; display:inline-block; background:#fbbf24; box-shadow:0 0 0 3px #fbbf2435; }
.sc-active .sc-dot { background:#6ee7b7; animation:sc-beacon 2s infinite; }
.sc-orbits { position:absolute; width:230px; height:230px; border:1px solid #c7d2fe46; border-radius:50%; right:1.2rem; top:12%; pointer-events:none; transform:rotateX(56deg) rotateZ(-25deg); }
.sc-orbits:before, .sc-orbits:after { content:""; position:absolute; border-radius:50%; inset:19px; border:1px solid #c7d2fe36; }
.sc-orbits:after { inset:-18px; border-style:dashed; opacity:.6; }
.sc-orbit-dot { position:absolute; inset:-4px; border-radius:50%; animation:sc-orbit 11s linear infinite; }
.sc-orbit-dot:before { content:""; position:absolute; top:50%; left:0; height:8px; width:8px; border-radius:50%; background:#fef3c7; box-shadow:0 0 16px 4px #f59e0b; }
.sc-flight { position:absolute; z-index:2; bottom:1.25rem; right:1.35rem; border:1px solid #ffffff44; border-radius:15px; background:#142143cf; padding:.72rem 1rem; backdrop-filter:blur(12px); animation:sc-floatin .9s .5s both; }
.sc-flight small { display:block; color:#c7d2fe; font-size:.72rem; }
.sc-flight strong { color:#fff; font-size:1.05rem; display:block; }
.sc-flight em { display:inline-block; font-style:normal; color:#ffdfa4; font-size:.76rem; margin-top:.2rem; }
.sc-overview { display:grid; grid-template-columns:1.25fr 1fr 1fr; gap:.7rem; margin-top:.8rem; }
.sc-stat { position:relative; overflow:hidden; border-radius:18px; background:#fff; border:1px solid #e1e5ef; padding:1rem; min-height:104px; animation:sc-content .5s calc(var(--i)*.08s) both; }
.sc-stat:first-child { background:linear-gradient(135deg,#fef3d8,#fffaf0); border-color:#f2dcac; }
.sc-stat small { display:block; font-size:.8rem; color:#59657c; font-weight:600; }
.sc-stat strong { display:block; font-size:clamp(1.3rem,2.3vw,1.95rem); font-family:Fraunces,Georgia,serif; font-weight:700; color:#17203f; line-height:1.25; margin:.15rem 0; }
.sc-stat span { display:block; font-size:.78rem; color:#626e85; }
.sc-flow { display:flex; align-items:center; margin:1.05rem 0 .65rem; padding:1rem; border:1px solid #e5e7f1; border-radius:18px; background:#f7f8ff; gap:0; }
.sc-stage { flex:1; display:flex; gap:.6rem; align-items:center; min-width:0; }
.sc-icon { color:#4f46e5; width:2.1rem; height:2.1rem; flex:none; display:grid; place-items:center; border:1px solid #d9defb; border-radius:11px; background:white; font-size:1.2rem; font-weight:700; }
.sc-stage b { display:block; color:#18223b; font-size:.85rem; }
.sc-stage small { display:block; color:#64748b; font-size:.72rem; }
.sc-line { flex:0 1 24px; height:1px; margin:0 .45rem; background:linear-gradient(90deg,#c7d2fe,#818cf8); }
.st-key-sc_time, .st-key-sc_preferences, .st-key-sc_confirm { background:white; border:1px solid #e4e7f0!important; border-radius:22px!important; padding:1.15rem!important; box-shadow:0 12px 32px -27px #2535646b; }
.st-key-sc_time { border-top:3px solid #f5b951!important; }
.st-key-sc_preferences { border-top:3px solid #7773e8!important; }
.st-key-sc_confirm { background:#f4f3ff!important; border-color:#dcdafe!important; }
.sc-panel-title { display:flex; align-items:center; gap:.7rem; margin-bottom:.4rem; }
.sc-panel-title strong { color:#18223b; padding:0; margin:0; font-family:Fraunces,Georgia,serif; font-size:1.4rem; }
.sc-panel-title > span { color:#4f46e5; font-size:1.25rem; display:grid; place-items:center; width:36px; height:36px; flex:none; background:#eeedff; border-radius:10px; }
.st-key-sc_presets button { border-radius:13px!important; min-height:2.7rem; font-weight:700; transition:transform .2s,box-shadow .2s; }
.st-key-sc_presets button:hover { transform:translateY(-3px); box-shadow:0 6px 13px #4f46e52b; }
.sc-window { border-radius:15px; background:#111b38; color:white; padding:.9rem 1rem; margin:.4rem 0; }
.sc-window-label { display:flex; flex-wrap:wrap; gap:.25rem .8rem; justify-content:space-between; font-size:.79rem; color:#c7d2fe; }
.sc-clockline { position:relative; height:7px; border-radius:10px; margin:.85rem 0 .55rem; background:#394766; overflow:hidden; }
.sc-clockline i { display:block; position:absolute; top:0; height:100%; border-radius:5px; background:linear-gradient(90deg,#fdba74,#fbbf24,#a5b4fc); box-shadow:0 0 11px #fbbe67; animation:sc-grow .65s ease both; transform-origin:left; }
.sc-clockticks { display:flex; justify-content:space-between; font-size:.65rem; color:#aab6d7; }
.sc-confirm-info { color:#353275; font-size:.92rem; margin:0; }
.sc-empty { border-radius:22px; border:1px solid #dce1f2; overflow:hidden; padding:1.6rem; background:radial-gradient(ellipse at 50% 0%,#e1e5ff,transparent 66%),#f8f9ff; text-align:center; }
.sc-empty-orbit { width:66px; height:66px; margin:0 auto .9rem; border:1px solid #adb6e6; border-radius:50%; display:grid; place-items:center; position:relative; color:#655bc9; font-size:2rem; }
.sc-empty-orbit:after { content:""; position:absolute; inset:-5px; border-top:2px solid #7773e8; border-radius:50%; animation:sc-orbit 6s infinite linear; }
.sc-empty b { display:block; font-family:Fraunces,Georgia,serif; font-size:1.2rem; color:#263257; }
.sc-empty p { margin:.4rem 0 0; color:#64748b; font-size:.92rem; }
.sc-runbar { display:flex; height:9px; border-radius:999px; overflow:hidden; background:#e5e7ef; margin:.5rem 0 1rem; }
.sc-runbar i { display:block; animation:sc-grow .65s ease both; transform-origin:left; }
.st-key-sc_roles,.st-key-sc_matches { background:white; border:1px solid #e4e7f0!important; border-radius:22px!important; padding:1.15rem!important; }
.st-key-sc_roles button { border-radius:999px!important; transition:transform .18s,background .18s; }
.st-key-sc_roles button:hover { transform:translateY(-2px); }
.st-key-sc_matches { background:linear-gradient(140deg,#f0fdf7,white 60%); border-color:#cdebdc!important; }
.sc-match-summary { display:flex; align-items:center; gap:.85rem; margin:.3rem 0 .8rem; }
.sc-match-number { flex:none; min-width:3.6rem; border-radius:16px; padding:.4rem .8rem; color:#047857; background:#d1fae5; font-family:Fraunces,Georgia,serif; font-size:2rem; font-weight:700; text-align:center; animation:sc-floatin .5s both; }
.sc-match-summary b { display:block; font-size:1.15rem; color:#164e3e; }
.sc-match-summary small { display:block; color:#526477; }
.sc-match-card { border:1px solid #dce7e4; background:white; border-radius:13px; padding:.7rem .85rem; margin:.4rem 0; animation:sc-content .45s both; animation-delay:calc(var(--i)*.12s); }
.sc-match-card b { color:#17203f; display:block; }
.sc-match-card small { color:#64748b; display:block; }
.sc-skill { display:inline-block; border:1px solid #bce8d4; color:#047857; background:#ecfdf5; border-radius:999px; font-size:.73rem; padding:.12rem .48rem; margin:.35rem .2rem 0 0; }
.sc-pending { color:#92400e; background:#fff7df; border:1px solid #f4d78b; border-radius:12px; padding:.7rem 1rem; animation:sc-content .5s both; }
@keyframes sc-reveal { from { transform:translateY(-13%) scale(1.15); opacity:.3; } to { transform:none; opacity:1; } }
@keyframes sc-content { from { transform:translateY(12px); opacity:0; } to { transform:none; opacity:1; } }
@keyframes sc-floatin { from { transform:translateY(24px) scale(.88); opacity:0; } to { transform:none; opacity:1; } }
@keyframes sc-orbit { to { transform:rotate(360deg); } }
@keyframes sc-grow { from { transform:scaleX(0); } to { transform:scaleX(1); } }
@keyframes sc-beacon { 70% { box-shadow:0 0 0 8px #6ee7b700; } 100% { box-shadow:0 0 0 0 #6ee7b700; } }
@media(max-width:900px){.sc-orbits { width:145px;height:145px;right:.8rem;top:15%;}.sc-hero { min-height:290px; }.sc-content {max-width:76%;}.sc-flight { padding:.55rem .75rem; }}
@media(max-width:600px){.sc-hero { padding:1.4rem 1.15rem; min-height:320px; }.sc-content {max-width:100%;}.sc-hero:after{background:linear-gradient(90deg,#080e25d9,#080e2555),linear-gradient(0deg,#080e25cc,transparent);}.sc-orbits { display:none; }.sc-flight{left:1.15rem;right:auto;bottom:1rem;}.sc-overview{grid-template-columns:1fr 1fr;}.sc-stat:first-child{grid-column:span 2;}.sc-flow{display:grid;grid-template-columns:1fr 1fr;gap:1rem;}.sc-line{display:none;}}
@media(prefers-reduced-motion:reduce){.sc-scene,.sc-content,.sc-flight,.sc-orbit-dot,.sc-stat,.sc-dot,.sc-clockline i,.sc-runbar i,.sc-empty-orbit:after,.sc-pending,.sc-match-card,.sc-match-number{animation:none!important;} .st-key-sc_presets button:hover { transform:none; }}
</style>
"""


def hero(saved, zone):
    st.markdown(CSS, unsafe_allow_html=True)
    active = bool(saved.get("enabled"))
    now = datetime.now(ZoneInfo(zone))
    status = "Schedule enabled" if active else "Schedule paused" if saved else "Ready to schedule"
    next_label = "Set your first run"
    if active:
        first = datetime.fromisoformat(saved["first"]).date()
        last = datetime.fromisoformat(saved["last"]).date()
        today_start = datetime.combine(now.date(), time.fromisoformat(saved["start"]), now.tzinfo)
        today_end = datetime.combine(now.date(), time.fromisoformat(saved["end"]), now.tzinfo)
        next_day = max(first, now.date() + timedelta(days=now >= today_end))
        if next_day > last:
            status, next_label, active = "Schedule ended", "Date range complete", False
        elif first <= now.date() <= last and today_start <= now < today_end:
            next_label = "Today's window is open"
        else:
            next_label = f"{next_day:%b %d} · {clock_label(time.fromisoformat(saved['start']))}"
    st.markdown(f"""
    <div class="sc-hero">
      <div class="sc-scene" style="background-image:url(data:image/jpeg;base64,{art('schedule')})"></div>
      <div class="sc-orbits" aria-hidden="true"><div class="sc-orbit-dot"></div></div>
      <div class="sc-content"><span class="sc-tag {'sc-active' if active else ''}"><i class="sc-dot"></i>{status}</span>
      <h1>Scheduled Apply</h1><p>While you rest, Dhruva finds your best-fit jobs and prepares a personal application for each opportunity.</p></div>
      <div class="sc-flight"><small>Application window</small><strong>{escape(next_label)}</strong><em>{escape(zone.replace('_', ' '))}</em></div>
    </div>""", unsafe_allow_html=True)


def overview(saved, run_count, pending):
    values = [
        ("Daily limit", str(saved["count"]) + " jobs" if saved else "Choose a limit", "Your saved schedule" if saved else "Up to 50 each day"),
        ("Scheduled runs", str(run_count), "Recorded daily runs"),
        ("Needs attention", str(pending), "Questions or verification"),
    ]
    cards = "".join(f'<div class="sc-stat" style="--i:{i}"><small>{escape(label)}</small><strong>{escape(value)}</strong><span>{escape(detail)}</span></div>'
                    for i, (label, value, detail) in enumerate(values))
    st.markdown(f'<div class="sc-overview">{cards}</div>', unsafe_allow_html=True)


def flow():
    stages = [("⌕", "Find", "Fresh jobs"), ("✦", "Tailor", "Unique documents"), ("↗", "Send", "Automatic forms"), ("◉", "Alert", "When you are needed")]
    parts = [f'<div class="sc-stage"><span aria-hidden="true" class="sc-icon">{icon}</span><div><b>{title}</b><small>{detail}</small></div></div>'
             for icon, title, detail in stages]
    st.markdown('<div class="sc-flow">' + '<i class="sc-line"></i>'.join(parts) + '</div>', unsafe_allow_html=True)


def title(icon, text):
    st.markdown(f'<div class="sc-panel-title"><span aria-hidden="true">{icon}</span><strong>{escape(text)}</strong></div>', unsafe_allow_html=True)


def clock_label(value):
    return value.strftime("%I:%M %p").lstrip("0")


def window(start, end):
    begin = (start.hour * 60 + start.minute) / 1440 * 100
    finish = (end.hour * 60 + end.minute) / 1440 * 100
    width = max(0, finish - begin)
    st.markdown(f'<div class="sc-window"><div class="sc-window-label"><b>Daily application window</b><span>{clock_label(start)} – {clock_label(end)}</span></div>'
                f'<div class="sc-clockline"><i style="left:{begin:.2f}%;width:{width:.2f}%"></i></div>'
                '<div class="sc-clockticks"><span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span><span>12 AM</span></div></div>', unsafe_allow_html=True)


def empty():
    st.markdown('<div class="sc-empty"><div class="sc-empty-orbit" aria-hidden="true">✦</div><b>Your first daily run is on the horizon</b>'
                '<p>When the scheduled window begins, your actual application activity will appear here.</p></div>', unsafe_allow_html=True)


def progress(counts, target):
    colors = ("#10b981", "#f59e0b", "#7773e8", "#ef6b6d")
    total = max(target, sum(counts), 1)
    segments = "".join(f'<i style="width:{n/total*100:.2f}%;background:{color}"></i>' for n, color in zip(counts, colors) if n)
    st.markdown(f'<div class="sc-runbar" aria-hidden="true">{segments}</div>', unsafe_allow_html=True)


def matches(results, reviewed, total, count):
    label = "Suitable jobs" if len(results) != 1 else "Suitable job"
    detail = f"{reviewed} job{'s' if reviewed != 1 else ''} reviewed"
    if total > reviewed:
        detail += f" from {total} matching your search filters"
    detail += f" · up to {min(len(results), count)} in your daily plan"
    st.markdown(f'<div class="sc-match-summary"><span class="sc-match-number">{len(results)}</span>'
                f'<div><b>{label} for your resume</b><small>{escape(detail)}</small></div></div>', unsafe_allow_html=True)
    for index, result in enumerate(results[:3]):
        job = result["job"]
        skills = "".join(f'<span class="sc-skill">{escape(skill)}</span>' for skill in result["match"]["found_in_resume"][:5])
        st.markdown(f'<div class="sc-match-card" style="--i:{index}"><b>{escape(job["title"])}</b>'
                    f'<small>{escape(job["company"])} · {escape(job.get("location") or "Location not listed")} · {"Great fit" if result["fit"] == "good" else "Stretch fit"}</small>'
                    f'{skills}</div>', unsafe_allow_html=True)
