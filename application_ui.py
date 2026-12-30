"""Application activity dashboard and visual progress of individual applications."""
from html import escape

import streamlit as st

CSS = """
<style>
/* Application overview */
.aa-activity { display:grid; grid-template-columns:minmax(0,1.25fr) minmax(0,1fr); gap:.8rem; margin:.35rem 0 1.4rem; }
.aa-total { isolation:isolate; position:relative; overflow:hidden; min-height:238px; display:flex; flex-direction:column; justify-content:space-between; border-radius:24px; padding:1.3rem; color:#fff; background:radial-gradient(ellipse at 100% 0%,#474299 0%,transparent 54%), linear-gradient(145deg,#111735,#202755); box-shadow:0 16px 36px -24px #242e66aa; animation:aa-rise .45s both; }
.aa-total::before { content:""; position:absolute; z-index:-1; right:-46px; bottom:-58px; width:235px; height:235px; border:1px solid #a5b4fc30; border-radius:50%; box-shadow:0 0 0 30px #a5b4fc0c,0 0 0 60px #a5b4fc08; pointer-events:none; }
.aa-total-label { font-size:.86rem; font-weight:650; color:#dee4ff; display:flex; justify-content:space-between; gap:.6rem; align-items:center; }
.aa-total-label span { font-size:.7rem; font-weight:600; color:#c6d1fa; border:1px solid #c7d2fe44; padding:.22rem .45rem; border-radius:999px; white-space:nowrap; }
.aa-total-body { display:flex; justify-content:space-between; align-items:center; gap:.65rem; padding:.2rem 0; }
.aa-total-number b { display:block; font-size:clamp(2.65rem,5.3vw,4.5rem); line-height:1; font-family:Fraunces,Georgia,serif; letter-spacing:-.04em; color:#fff; font-variant-numeric:tabular-nums; }
.aa-total-number small { display:block; color:#d2dbff; font-size:.9rem; margin-top:.4rem; }
.aa-ring { position:relative; flex:none; width:clamp(74px,12vw,104px); aspect-ratio:1; display:grid; place-items:center; border-radius:50%; background:conic-gradient(#74f2c2 0% var(--sent),#ffffff18 var(--sent) 100%); box-shadow:0 0 24px #6ee7b71c; animation:aa-orbit-enter .8s .14s both; }
.aa-ring::before { content:""; position:absolute; inset:7px; border:1px solid #ffffff13; border-radius:50%; background:#1f2850; }
.aa-ring-inner { position:relative; text-align:center; line-height:1.1; }
.aa-ring-inner b { color:#fff; font-size:1.3rem; font-variant-numeric:tabular-nums; display:block; }
.aa-ring-inner small { color:#c7d2fe; font-size:.68rem; }
.aa-ring::after { content:""; border-radius:50%; position:absolute; inset:-5px; border:1px dashed #a5b4fc55; animation:aa-spin 18s linear infinite; }
.aa-total-bar { display:flex; gap:4px; height:7px; background:#ffffff13; border-radius:999px; overflow:hidden; }
.aa-total-bar i { display:block; border-radius:999px; animation:aa-grow .8s .15s both; transform-origin:left; }
.aa-total-foot { color:#cbd5ff; font-size:.78rem; margin-top:.55rem; }
.aa-metrics { display:grid; grid-template-rows:repeat(3,1fr); gap:.55rem; }
.aa-metric { position:relative; overflow:hidden; border:1px solid #e0e5f0; border-radius:18px; background:#fff; display:flex; align-items:center; gap:.65rem; padding:.8rem .88rem; animation:aa-rise .45s calc(var(--i)*.08s) both; }
.aa-metric .aa-metric-icon { flex:none; display:grid; place-items:center; color:var(--accent); background:var(--tint); border:1px solid var(--edge); width:39px; height:39px; border-radius:13px; font-size:1.1rem; font-weight:700; }
.aa-metric .aa-metric-label { flex:1; min-width:0; font-size:.91rem; color:#26334b; font-weight:650; }
.aa-metric .aa-metric-label small { display:block; font-size:.72rem; color:#66738c; font-weight:400; margin-top:.1rem; }
.aa-metric strong { color:var(--accent); font-variant-numeric:tabular-nums; font-family:Fraunces,Georgia,serif; font-size:1.9rem; font-weight:700; line-height:1; }
.aa-metric.attention { --accent:#925016; --tint:#fff3d8; --edge:#f6dfaa; }
.aa-metric.working { --accent:#5145ca; --tint:#eeecff; --edge:#ded9ff; }
.aa-metric.paused { --accent:#a63e4d; --tint:#ffedf0; --edge:#f2cdd3; }
.aa-metric.attention.present { background:linear-gradient(120deg,#fff9ec,#fff); border-color:#f3c97d; }
.aa-metric.working.present .aa-metric-icon { animation:aa-beacon 2s infinite; }
.aa-activity-head { display:flex; align-items:center; flex-wrap:wrap; justify-content:space-between; gap:.6rem; margin:0 0 .45rem; }
.aa-activity-head b { display:block; font-family:Fraunces,Georgia,serif; font-size:clamp(1.4rem,2.8vw,2rem); color:#19213a; line-height:1.2; }
.aa-activity-head small { display:block; color:#64748b; margin-top:.2rem; font-size:.86rem; }
.aa-activity-status { color:#047857; background:#e9f9f1; border:1px solid #bfe7d3; padding:.4rem .7rem; border-radius:999px; font-size:.78rem; display:inline-flex; align-items:center; gap:.4rem; font-weight:700; }
.aa-activity-status.attention { background:#fff5df; color:#985412; border-color:#f1d49d; }
.aa-activity-status i { width:7px; height:7px; border-radius:50%; background:currentColor; }
.aa-activity-status.attention i { animation:aa-beacon 2s infinite; }
.st-key-aa_history_filters { background:#f0f1f9; padding:.65rem .8rem; border-radius:15px; margin-bottom:.55rem; }
.st-key-aa_history_filters button { border-radius:11px!important; }
.st-key-aa_history_filters button:hover { box-shadow:0 4px 12px #393e8120; }
/* Individual cards */
[class*="st-key-ap_"] { position:relative; background:white!important; border:1px solid #e0e5f0!important; border-radius:21px!important; padding:1.05rem!important; box-shadow:0 8px 24px -22px #21284e99; transition:transform .2s,border-color .2s,box-shadow .2s; }
[class*="st-key-ap_"]:has(.aa-application) { animation:aa-rise .4s both; animation-delay:calc(var(--row,0)*45ms); }
[class*="st-key-ap_"]:has(.aa-application):hover { transform:translateY(-2px); border-color:#c7d2fe!important; box-shadow:0 12px 26px -20px #34337175; }
[class*="st-key-ap_"]:has(.aa-application[data-tone="active"]) { border-color:#beb8ff!important; background:linear-gradient(125deg,#fff,#f5f3ff)!important; }
[class*="st-key-ap_"]:has(.aa-application[data-tone="attention"]) { border-color:#eed19b!important; background:linear-gradient(125deg,#fff,#fffbf2)!important; }
[class*="st-key-ap_"]:has(.aa-application[data-tone="paused"]) { border-color:#ead3dc!important; }
.aa-application { display:flex; flex-direction:column; gap:.9rem; position:relative; }
.aa-app-top { display:flex; align-items:center; gap:.8rem; }
.aa-app-top .lg { flex:none; height:47px; width:47px; border-radius:13px; border:1px solid #e7e9f0; background-color:#fff; }
.aa-app-name { flex:1; min-width:0; }
.aa-app-name b { display:block; color:#1c253c; font-size:1.06rem; font-weight:750; line-height:1.3; }
.aa-app-name small { display:block; color:#43506a; font-size:.91rem; line-height:1.4; overflow-wrap:anywhere; margin:.18rem 0; }
.aa-app-location { color:#728098; font-size:.76rem; line-height:1.3; }
.aa-state-pill { flex:none; display:inline-flex; align-items:center; gap:.35rem; border:1px solid #d9dfed; color:#55627a; background:#f6f7fc; border-radius:999px; padding:.34rem .55rem; font-size:.76rem; font-weight:700; white-space:nowrap; max-width:43%; overflow:hidden; text-overflow:ellipsis; }
.aa-state-pill::before { content:""; width:7px; height:7px; flex:none; border-radius:50%; background:currentColor; }
.aa-application[data-tone="sent"] .aa-state-pill { color:#08784e; background:#e9f9f1; border-color:#b9e8d0; }
.aa-application[data-tone="active"] .aa-state-pill { background:#eeeaff; color:#5441cb; border-color:#d9d1ff; }
.aa-application[data-tone="attention"] .aa-state-pill { background:#fff3d8; color:#955114; border-color:#efdaa8; }
.aa-application[data-tone="paused"] .aa-state-pill { background:#ffedf0; color:#a33f55; border-color:#f3d1d8; }
.aa-application[data-tone="active"] .aa-state-pill::before { animation:aa-beacon 1.8s infinite; }
.aa-track { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); background:#f5f7fb; border:1px solid #edf0f7; border-radius:14px; padding:.72rem .75rem; position:relative; }
.aa-step { display:flex; align-items:center; gap:.43rem; min-width:0; color:#7d879b; font-size:.77rem; font-weight:600; position:relative; }
.aa-step:not(:last-child)::after { content:""; height:2px; flex:1; margin:0 .4rem 0 .05rem; background:#d6deeb; border-radius:10px; min-width:5px; }
.aa-step i { flex:none; display:grid; place-items:center; border:1px solid #dbe2ee; border-radius:50%; width:24px; height:24px; font-style:normal; font-size:.72rem; background:#fff; color:#a0abc0; }
.aa-step.on { color:#08734c; }
.aa-step.on i { background:#e3f7eb; color:#078755; border-color:#b5e7c9; }
.aa-step.on:not(:last-child)::after { background:linear-gradient(90deg,#10b981,#8adbb2); animation:aa-grow .6s both; transform-origin:left; }
.aa-step.now { color:#5043c5; }
.aa-step.now i { color:#6052d7; border-color:#b8aff8; background:#eeebff; animation:aa-beacon 2s infinite; }
.aa-step.bad { color:#b14c5b; }
.aa-step.bad i { color:#b14c5b; background:#ffedf0; border-color:#f2cdd4; }
.aa-app-footer { display:flex; justify-content:space-between; flex-wrap:wrap; gap:.4rem; align-items:center; font-size:.78rem; color:#64748b; }
.aa-app-footer b { color:#334155; font-weight:650; }
.aa-app-docs { color:#64748b; font-size:.76rem; display:flex; flex-wrap:wrap; gap:.4rem; }
.aa-app-docs span { display:inline-flex; align-items:center; gap:.22rem; border:1px solid #e1e6ef; padding:.18rem .45rem; border-radius:7px; background:#fff; }
@keyframes aa-rise { from {opacity:0; transform:translateY(9px);} to {opacity:1; transform:none;} }
@keyframes aa-grow { from {transform:scaleX(0);} to {transform:scaleX(1);} }
@keyframes aa-orbit-enter { from {opacity:0;transform:scale(.75) rotate(-12deg);} to {opacity:1;transform:none;} }
@keyframes aa-spin { to {transform:rotate(360deg);} }
@keyframes aa-beacon { 0% {box-shadow:0 0 0 0 #9692ee77;} 75%,100% {box-shadow:0 0 0 6px #9692ee00;} }
@media(max-width:680px) {
 .aa-activity { grid-template-columns:1fr; }
 .aa-total { min-height:190px; }
 .aa-metrics { grid-template-columns:repeat(3,minmax(0,1fr)); grid-template-rows:auto; }
 .aa-metric { display:grid; grid-template-columns:1fr; gap:.35rem; padding:.55rem; }
 .aa-metric strong { grid-row:2; }
 .aa-metric .aa-metric-label { font-size:.75rem; }
 .aa-metric .aa-metric-label small { display:none; }
 .aa-metric .aa-metric-icon { width:29px; height:29px; border-radius:9px; }
 .aa-app-top { flex-wrap:wrap; }
 .aa-state-pill { margin-left:55px; max-width:100%; }
 .aa-track { padding:.65rem .4rem; }
 .aa-step { font-size:.69rem; gap:.2rem; }
 .aa-step i { width:19px; height:19px; }
 .aa-step:not(:last-child)::after { margin-right:.2rem; }
}
@media(prefers-reduced-motion:reduce) {
 .aa-total,.aa-ring,.aa-ring::after,.aa-total-bar i,.aa-metric,.aa-step i,.aa-step::after,.aa-state-pill::before,.aa-activity-status i,[class*="st-key-ap_"]:has(.aa-application),.aa-metric.working.present .aa-metric-icon {animation:none!important;}
 [class*="st-key-ap_"]:has(.aa-application):hover { transform:none; }
}
</style>
"""


def overview(groups):
    total = groups["All"]
    sent = groups["Sent"]
    ratio = round(100 * sent / total) if total else 0
    segments = [(sent, "#70e8b2"), (groups["Needs you"], "#fbc876"),
                (groups["On the way"], "#a8a0ff"), (groups["Did not go"], "#f38f9b")]
    bar = "".join(f'<i style="width:{count/total*100:.3f}%;background:{color}"></i>'
                  for count, color in segments if count and total)
    entries = [
        ("attention", "!", "Needs your input", "Questions and verification", groups["Needs you"]),
        ("working", "↗", "In progress", "Applying and waiting in line", groups["On the way"]),
        ("paused", "Ⅱ", "Paused or failed", "Review or resolve", groups["Did not go"]),
    ]
    metrics = "".join(
        f'<div class="aa-metric {tone} {"present" if count else ""}" style="--i:{i}">'
        f'<span class="aa-metric-icon" aria-hidden="true">{icon}</span><div class="aa-metric-label">{label}<small>{detail}</small></div>'
        f'<strong>{count}</strong></div>' for i, (tone, icon, label, detail, count) in enumerate(entries))
    st.markdown(
        f'<div class="aa-activity"><div class="aa-total"><div class="aa-total-label">Applications sent<span>{total} total</span></div>'
        f'<div class="aa-total-body"><div class="aa-total-number"><b>{sent}</b><small>Successfully sent</small></div>'
        f'<div class="aa-ring" style="--sent:{ratio}%"><div class="aa-ring-inner"><b>{ratio}%</b><small>of total</small></div></div></div>'
        f'<div><div class="aa-total-bar" aria-hidden="true">{bar}</div><div class="aa-total-foot">{sent} of {total} applications sent</div></div>'
        f'</div><div class="aa-metrics">{metrics}</div></div>', unsafe_allow_html=True)


def activity_heading(groups):
    needs = groups["Needs you"]
    working = groups["On the way"]
    if needs:
        status = f"{needs} need{'s' if needs == 1 else ''} your input"
    elif working:
        status = "Queue in progress"
    else:
        status = "No questions pending"
    st.markdown(f'<div class="aa-activity-head"><div><b>Application activity</b><small>Follow each job from preparation to submission.</small></div>'
                f'<span class="aa-activity-status {"attention" if needs else ""}"><i></i>{escape(status)}</span></div>', unsafe_allow_html=True)


def application_card(kit, logo_html, state, marks, words, date_text):
    if state == "sent":
        tone = "sent"
    elif state in ("ask", "code", "check", "document", "robot", "window", "policy_clear"):
        tone = "attention"
    elif state in ("queued", "waiting", "filling"):
        tone = "active"
    elif state in ("failed", "skip", "unsure"):
        tone = "paused"
    else:
        tone = "default"
    icons = {"on": "✓", "now": "●", "bad": "!", "": "○"}
    steps = "".join(f'<div class="aa-step {mark}"><i aria-hidden="true">{icons[mark]}</i><span>{label}</span></div>'
                    for mark, label in zip(marks, ("Started", "Filled in", "Sent")))
    location = kit.get("place") or ""
    location_html = f'<div class="aa-app-location">{escape(location)}</div>' if location else ""
    docs = []
    if state == "sent" and kit.get("resume"):
        docs.append("Resume")
    if state == "sent" and kit.get("letter"):
        docs.append("Cover letter")
    doc_html = "".join(f'<span>✓ {label}</span>' for label in docs)
    footer = ""
    if date_text or docs:
        footer = f'<div class="aa-app-footer"><span>{escape(date_text)}</span><div class="aa-app-docs">{doc_html}</div></div>'
    return (f'<div class="aa-application" data-tone="{tone}"><div class="aa-app-top">{logo_html}'
            f'<div class="aa-app-name"><b>{escape(kit["company"])}</b><small>{escape(kit["title"])}</small>{location_html}</div>'
            f'<span class="aa-state-pill">{escape(words)}</span></div><div class="aa-track">{steps}</div>{footer}</div>')
