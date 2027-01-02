"""The "How it works" page: a star travels down a path from night to sunrise, past six stops."""
from icons import icon
from logos import logo

STAR = "<svg viewBox='0 0 64 64'><path fill='#FDE68A' d='M32 0 35.5 28.5 64 32 35.5 35.5 32 64 28.5 35.5 0 32 28.5 28.5z'/></svg>"

TRIP_CSS = """
<style>
[data-testid="stMain"] { overflow-x: hidden; }
.trip { position: relative; width: calc(var(--page) - 2.4rem); margin-left: calc(50% - var(--page) / 2 + 1.2rem); border-radius: 34px 34px 0 0; overflow: hidden; color: #FFFFFF;
    background: linear-gradient(180deg, #0B0A20 0, #14122F 16%, #1E1B4B 42%, #2E2A78 64%, #4338CA 82%, #A78BFA 91%, #FBD5B5 96%, #FBFAF7 100%); padding-bottom: 24rem; }
.trip .dust { position: absolute; left: 0; top: 0; width: 2px; height: 2px; border-radius: 50%; animation: dust 5s ease-in-out infinite; }
.trip-top { text-align: center; padding: 5.5rem 1.4rem 7rem; position: relative; }
.trip-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.7rem, 7vw, 5.6rem); font-weight: 700; line-height: 1; letter-spacing: -0.02em; }
.trip-h em { display: block; font-style: normal; color: #FCD34D; }
.trip-p { color: #D6DAFE; font-size: 1.2rem; line-height: 1.6; max-width: 540px; margin: 1.4rem auto 0; }

/* The path, and the star that travels on it */
.road { position: absolute; left: 0; top: 0; width: 100%; height: 100%; pointer-events: none; }
.road path { fill: none; stroke-linecap: round; }
.road .plan { stroke: #A5B4FC; stroke-opacity: 0.4; stroke-width: 2; stroke-dasharray: 2 12; }
.road .done { stroke: #FCD34D; stroke-width: 4; filter: drop-shadow(0 0 8px #FCD34D); }
.guide { position: absolute; left: 0; top: 0; width: 74px; height: 74px; margin: -37px 0 0 -37px; filter: drop-shadow(0 0 22px #FCD34D); opacity: 0; }
.js-on .guide { opacity: 1; }
.guide svg { width: 100%; height: 100%; animation: spinstar 14s linear infinite; }

/* One stop: words on one side, a live demo on the other, the path in the middle */
.stop { position: relative; width: 90%; margin: 0 auto 9rem; display: grid; grid-template-columns: 1fr clamp(70px, 12vw, 150px) 1fr; align-items: center; }
.stop .pin { grid-column: 2; grid-row: 1; justify-self: center; width: 18px; height: 18px; border-radius: 50%; background: #1E1B4B; border: 3px solid #A5B4FC; transition: all 0.5s; position: relative; z-index: 1; }
.stop.on .pin { background: #FCD34D; border-color: #FCD34D; box-shadow: 0 0 0 8px rgba(252, 211, 77, 0.2); }
.stop .say { grid-column: 1; grid-row: 1; text-align: right; }
.stop .demo { grid-column: 3; grid-row: 1; }
.stop.flip .say { grid-column: 3; text-align: left; }
.stop.flip .demo { grid-column: 1; }
.say b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: clamp(1.9rem, 4vw, 3.1rem); line-height: 1.05; margin-bottom: 0.7rem; }
.say p { color: #D6DAFE; font-size: 1.06rem; line-height: 1.6; margin: 0; }
.say small { display: inline-block; margin-top: 0.9rem; color: #FCD34D; font-size: 0.92rem; font-weight: 600; }
.demo { position: relative; height: 320px; border-radius: 28px; overflow: hidden; background: #FFFFFF; color: #0F172A; box-shadow: 0 36px 70px -30px rgba(0, 0, 0, 0.8); transition: opacity 0.7s, transform 0.8s cubic-bezier(.2, .9, .3, 1); }
.demo.dark { background: radial-gradient(circle at 50% 40%, #3B36A8, #17143A 75%); }
.js-on .stop:not(.on) .demo { opacity: 0.25; transform: scale(0.88); }
.js-on .stop:not(.on) .demo * { animation-play-state: paused !important; }
.js-on .stop:not(.on) .say { opacity: 0.45; } .stop .say { transition: opacity 0.6s; }

/* 1. Upload: the file goes into the reader, only the words come out */
.feed { position: absolute; left: 0; right: 0; top: 0; height: 150px; overflow: hidden; display: flex; justify-content: center; }
.sheet { width: 128px; height: 150px; background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 10px 10px 0 0; padding: 0.9rem; font-size: 0.8rem; font-weight: 600; animation: feed 7s ease-in-out infinite; }
.sheet i { display: block; height: 6px; border-radius: 6px; background: #C7D2FE; margin-top: 0.55rem; }
.slot { position: absolute; left: 50%; top: 146px; width: 210px; height: 16px; margin-left: -105px; border-radius: 9px; background: #1E1B4B; box-shadow: 0 6px 16px -4px rgba(30, 27, 75, 0.6); }
.words { position: absolute; left: 1.2rem; right: 1.2rem; top: 184px; display: flex; flex-wrap: wrap; justify-content: center; gap: 0.45rem; }
.words span { background: #EEF2FF; color: #3730A3; border-radius: 999px; padding: 0.3rem 0.8rem; font-size: 0.86rem; font-weight: 600; animation: wordout 7s infinite; animation-delay: var(--d); }
.gone { position: absolute; left: 0; right: 0; bottom: 1.1rem; text-align: center; font-size: 0.88rem; font-weight: 600; color: #047857; animation: gone 7s infinite; }

/* 2. Discover: the skills light up and join */
.demo svg.map { width: 100%; height: 100%; }
.map line { stroke: #A5B4FC; stroke-width: 1.6; stroke-dasharray: 160; animation: draw 7s infinite; animation-delay: var(--d); }
.map circle { fill: #FDE68A; transform-box: fill-box; transform-origin: center; animation: light 7s infinite; animation-delay: var(--d); }
.map text { fill: #E0E7FF; font: 600 14px 'Inter', sans-serif; animation: light 7s infinite; animation-delay: var(--d); transform-box: fill-box; }

/* 3. Search: a beam sweeps past the companies */
.beam { position: absolute; left: 50%; top: 50%; width: 460px; height: 460px; margin: -230px; border-radius: 50%; background: conic-gradient(from 0deg, transparent 78%, rgba(252, 211, 77, 0.55)); animation: sweep 6s linear infinite; }
.rings { position: absolute; left: 50%; top: 50%; width: 130px; height: 130px; margin: -65px; border-radius: 50%; border: 1px solid rgba(199, 210, 254, 0.35); box-shadow: 0 0 0 55px rgba(199, 210, 254, 0.05), 0 0 0 56px rgba(199, 210, 254, 0.25); }
.demo .hit { position: absolute; width: 46px; height: 46px; margin: -23px; animation: hit 6s infinite; animation-delay: var(--d); }
.you { position: absolute; left: 50%; top: 50%; width: 44px; height: 44px; margin: -22px; }

/* 4. Match: the list sorts itself */
.sort { position: absolute; inset: 1.1rem 1.2rem; }
.row { position: absolute; left: 0; right: 0; top: 0; height: 62px; display: grid; grid-template-columns: 1fr auto; align-content: center; gap: 0.1rem 0.8rem; animation: 8s cubic-bezier(.5, 0, .2, 1) infinite; }
.row b { font-size: 0.98rem; } .row em { font-style: normal; font-weight: 700; color: #4338CA; grid-row: 1 / 3; grid-column: 2; align-self: center; font-size: 1.15rem; }
.row small { color: #64748B; }
.row.r0 { animation-name: sortA; } .row.r1 { animation-name: sortB; } .row.r2 { animation-name: sortC; } .row.r3 { animation-name: sortD; }

/* 5. Tailor: the old line leaves, the new line is written, then checked */
.pad { position: absolute; inset: 0; padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; justify-content: center; }
.pad .was { color: #64748B; line-height: 1.5; text-decoration: line-through 2px transparent; animation: strike 8s infinite; }
.pad .now { background: #ECFDF5; border-radius: 14px; padding: 0.9rem 1rem; font-weight: 600; line-height: 1.5; clip-path: inset(0 100% 0 0); animation: write 8s infinite; }
.pad .ok { display: flex; align-items: center; gap: 0.5rem; color: #047857; font-weight: 600; font-size: 0.94rem; animation: okay 8s infinite; animation-delay: var(--d); }

/* 6. Apply: you press the button */
.hand { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1rem; }
.hand .btn { background: #4338CA; color: #FFFFFF; font-weight: 600; border-radius: 14px; padding: 1rem 2.2rem; animation: press 6s infinite; }
.hand .sent { color: #047857; font-weight: 600; animation: sent 6s infinite; }
.arrow { position: absolute; left: 50%; top: 50%; width: 34px; height: 34px; filter: drop-shadow(0 4px 8px rgba(0, 0, 0, 0.35)); animation: aim 6s infinite; }

/* Can you fool Dhruva? */
.fool-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.2rem, 5vw, 3.8rem); font-weight: 700; line-height: 1.04; color: #0F172A; margin-top: 2rem; }
.fool-p { color: #475569; font-size: 1.12rem; line-height: 1.6; max-width: 760px; margin: 0.8rem 0 1.4rem; }
.st-key-fool_box { background: #F1EFEA; border-radius: 30px; padding: clamp(1.2rem, 3vw, 2.2rem); }
.true-line { background: #FFFFFF; border-radius: 16px; padding: 1rem 1.2rem; line-height: 1.55; color: #0F172A; } .true-line small { display: block; color: #64748B; margin-bottom: 0.3rem; }
.verdict { border-radius: 20px; padding: 1.4rem 1.5rem; animation: verdict 0.45s cubic-bezier(.2, 1.5, .4, 1); line-height: 1.55; }
.verdict b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: 1.7rem; margin-bottom: 0.4rem; }
.verdict ul { margin: 0.5rem 0 0; padding-left: 1.2rem; } .verdict li { margin-bottom: 0.3rem; }
.verdict.bad { background: #FEE2E2; color: #7F1D1D; } .verdict.good { background: #D1FAE5; color: #064E3B; }

/* What leaves your hands: three lanes */
.lanes { margin-top: 1.6rem; display: grid; gap: 0.9rem; }
.lane { position: relative; display: grid; grid-template-columns: 1fr 1.3fr 1fr; align-items: center; background: #1E1B4B; color: #FFFFFF; border-radius: 22px; padding: 1.3rem 1.6rem; overflow: hidden; }
.lane b { font-size: 1.08rem; } .lane span { color: #C7D2FE; font-size: 0.94rem; line-height: 1.5; text-align: right; }
.belt { position: relative; height: 44px; margin: 0 1.2rem; background: linear-gradient(90deg, #6366F1 50%, transparent 0) 0 50% / 16px 2px repeat-x; }
.parcel { position: absolute; top: 50%; left: 0; transform: translate(-10%, -50%); background: #FCD34D; color: #1E1B4B; border-radius: 10px; padding: 0.35rem 0.7rem; font-size: 0.8rem; font-weight: 700; white-space: nowrap; animation: ride 6s ease-in-out infinite; }
.parcel.swap::after { content: '[CONTACT_1]'; position: absolute; inset: 0; min-width: 100%; display: flex; align-items: center; justify-content: center; background: #A5B4FC; border-radius: 10px; animation: swap 6s infinite; }
.kept { color: #475569; margin-top: 1rem; line-height: 1.6; }

@keyframes dust { 50% { opacity: 0.35; } }
@keyframes spinstar { to { transform: rotate(360deg); } }
@keyframes feed { 0% { transform: translateY(-100%); } 14%, 24% { transform: translateY(14px); } 52%, 100% { transform: translateY(105%); } }
@keyframes wordout { 0%, 30% { opacity: 0; transform: translateY(-30px) scale(0.6); } 42%, 90% { opacity: 1; transform: none; } 97%, 100% { opacity: 0; } }
@keyframes gone { 0%, 58% { opacity: 0; } 66%, 90% { opacity: 1; } 97%, 100% { opacity: 0; } }
@keyframes light { 0% { opacity: 0; transform: scale(0); } 7% { opacity: 1; transform: scale(1.5); } 11%, 82% { opacity: 1; transform: scale(1); } 90%, 100% { opacity: 0; transform: scale(1); } }
@keyframes draw { 0%, 8% { stroke-dashoffset: 160; } 22%, 78% { stroke-dashoffset: 0; opacity: 1; } 88%, 100% { opacity: 0; stroke-dashoffset: 0; } }
@keyframes sweep { to { transform: rotate(360deg); } }
@keyframes hit { 0% { opacity: 1; transform: scale(1.35); box-shadow: 0 0 0 8px rgba(252, 211, 77, 0.4); } 14%, 60% { opacity: 1; transform: scale(1); box-shadow: none; } 100% { opacity: 0.35; transform: scale(0.92); } }
@keyframes sortA { 0%, 18% { transform: translateY(215px); } 38%, 90% { transform: translateY(0); } 100% { transform: translateY(215px); } }
@keyframes sortB { 0%, 18% { transform: translateY(0); } 38%, 90% { transform: translateY(72px); } 100% { transform: translateY(0); } }
@keyframes sortC { 0%, 18% { transform: translateY(143px); } 38%, 90% { transform: translateY(143px); } 100% { transform: translateY(143px); } }
@keyframes sortD { 0%, 18% { transform: translateY(72px); } 38%, 90% { transform: translateY(215px); opacity: 0.45; } 100% { transform: translateY(72px); opacity: 1; } }
@keyframes strike { 0%, 10% { text-decoration-color: transparent; } 22%, 92% { text-decoration-color: #64748B; } 100% { text-decoration-color: transparent; } }
@keyframes write { 0%, 25% { clip-path: inset(0 100% 0 0); } 52%, 92% { clip-path: inset(0); opacity: 1; } 100% { clip-path: inset(0); opacity: 0; } }
@keyframes okay { 0%, 52% { opacity: 0; transform: translateX(-14px); } 58%, 86% { opacity: 1; transform: none; } 92%, 100% { opacity: 0; } }
@keyframes aim { 0% { transform: translate(120px, 90px); } 35%, 60% { transform: translate(30px, -6px); } 42% { transform: translate(30px, -6px) scale(0.82); } 48% { transform: translate(30px, -6px); } 100% { transform: translate(120px, 90px); } }
@keyframes press { 0%, 38% { transform: none; } 42% { transform: scale(0.93); background: #312E81; } 48%, 100% { transform: none; } }
@keyframes sent { 0%, 46% { opacity: 0; transform: translateY(12px); } 54%, 88% { opacity: 1; transform: none; } 96%, 100% { opacity: 0; } }
@keyframes verdict { from { opacity: 0; transform: scale(0.94) translateY(12px); } }
@keyframes ride { 0%, 8% { left: 0; transform: translate(-10%, -50%); opacity: 1; } 70% { left: 100%; transform: translate(-90%, -50%); opacity: 1; } 82%, 100% { left: 100%; transform: translate(-90%, -50%) scale(0.4); opacity: 0; } }
@keyframes swap { 0%, 30% { opacity: 0; } 36%, 100% { opacity: 1; } }

@media (max-width: 1000px) { .say p { font-size: 1rem; } .demo { height: 300px; } }
/* Phones: the path runs down the left side */
@media (max-width: 760px) {
    .trip { padding-bottom: 14rem; }
    .stop { grid-template-columns: 40px 1fr; gap: 1.2rem 0.6rem; margin-bottom: 5rem; }
    .stop .pin { grid-column: 1; grid-row: 1; align-self: start; margin-top: 0.6rem; }
    .stop .say, .stop.flip .say { grid-column: 2; grid-row: 1; text-align: left; }
    .stop .demo, .stop.flip .demo { grid-column: 2; grid-row: 2; }
    .guide { width: 52px; height: 52px; margin: -26px 0 0 -26px; }
    .lane { grid-template-columns: 1fr; gap: 0.8rem; } .lane span { text-align: left; } .belt { margin: 0; }
}
/* Some people get dizzy from movement: show the finished picture instead */
@media (prefers-reduced-motion: reduce) {
    .trip *, .lane *, .verdict { animation: none !important; }
    .sheet { transform: translateY(40px); } .pad .now { clip-path: none; } .arrow { transform: translate(30px, -6px); }
    .row.r1 { transform: translateY(72px); } .row.r2 { transform: translateY(143px); } .row.r3 { transform: translateY(215px); }
    .js-on .stop:not(.on) .demo, .js-on .stop:not(.on) .say { opacity: 1; transform: none; }
}
</style>
"""

# Draws the path through every stop, then moves the star along it as the visitor scrolls
TRIP_JS = """
<script>
(function () {
    const main = document.querySelector('[data-testid="stMain"]');
    if (!main) return;
    document.documentElement.classList.add('js-on');
    let length = 0, marks = [], drawnFor = '';

    function drawRoad(trip) {
        const box = trip.getBoundingClientRect(), small = box.width < 740;
        const start = trip.querySelector('.trip-top').getBoundingClientRect();
        const points = [[box.width / 2, start.bottom - box.top - 70]];
        trip.querySelectorAll('.pin').forEach(function (pin) {
            const p = pin.getBoundingClientRect();
            points.push([p.left - box.left + p.width / 2, p.top - box.top + p.height / 2]);
        });
        points.push([small ? points[points.length - 1][0] : box.width / 2, box.height - 150]);
        let line = 'M' + points[0].join(' ');
        const done = trip.querySelector('.done');
        marks = [];
        for (let i = 1; i < points.length; i++) {
            const a = points[i - 1], b = points[i], swing = small ? 0 : (i % 2 ? 1 : -1) * Math.min(130, box.width * 0.09), gap = (b[1] - a[1]) * 0.45;
            line += ' C' + (a[0] + swing) + ' ' + (a[1] + gap) + ' ' + (b[0] + swing) + ' ' + (b[1] - gap) + ' ' + b[0] + ' ' + b[1];
            done.setAttribute('d', line);
            marks.push(done.getTotalLength());
        }
        trip.querySelector('.plan').setAttribute('d', line);
        length = done.getTotalLength();
        done.style.strokeDasharray = length;
    }

    window.dhruvaTrip = function () {
        const trip = document.querySelector('.trip');
        if (!trip) return;
        const box = trip.getBoundingClientRect(), size = Math.round(box.width) + 'x' + Math.round(box.height);
        if (size !== drawnFor) { drawRoad(trip); drawnFor = size; }
        // Find the point of the path that sits a little below the middle of the screen
        const done = trip.querySelector('.done'), wanted = window.innerHeight * 0.55 - box.top;
        let low = 0, high = length;
        for (let i = 0; i < 18; i++) {
            const half = (low + high) / 2;
            if (done.getPointAtLength(half).y < wanted) low = half; else high = half;
        }
        const here = done.getPointAtLength(low), guide = trip.querySelector('.guide');
        done.style.strokeDashoffset = length - low;
        guide.style.transform = 'translate(' + here.x + 'px,' + here.y + 'px)';
        trip.querySelectorAll('.stop').forEach(function (stop, i) { stop.classList.toggle('on', low >= marks[i] - 170); });
    };
    if (window.dhruvaTripNow) {
        window.dhruvaTripMain.removeEventListener('scroll', window.dhruvaTripNow);
        window.removeEventListener('resize', window.dhruvaTripNow);
    }
    window.dhruvaTripNow = window.dhruvaTrip;
    window.dhruvaTripMain = main;
    main.addEventListener('scroll', window.dhruvaTripNow, { passive: true });
    window.addEventListener('resize', window.dhruvaTripNow);
    [50, 400, 1200, 2500].forEach(function (wait) { setTimeout(window.dhruvaTrip, wait); });
})();
</script>
"""


def upload_demo():
    words = "".join(f"<span style='--d:{i * 0.14}s'>{w}</span>" for i, w in enumerate(["Python", "SQL", "2 internships", "Statistics", "Docker"]))
    lines = "".join(f"<i style='width:{w}%'></i>" for w in (95, 70, 88, 60, 80, 74))
    return f"<div class='demo'><div class='feed'><div class='sheet'>resume.pdf{lines}</div></div><div class='slot'></div><div class='words'>{words}</div><div class='gone'>Words kept. File deleted.</div></div>"


def discover_demo():
    stars = [("Python", 175, 90), ("SQL", 70, 140), ("PyTorch", 275, 125), ("Docker", 105, 235), ("Statistics", 215, 250), ("Git", 325, 215)]
    lines = "".join(
        f"<line style='--d:{0.5 + i * 0.35}s' x1='{stars[a][1]}' y1='{stars[a][2]}' x2='{stars[b][1]}' y2='{stars[b][2]}'/>"
        for i, (a, b) in enumerate([(0, 1), (0, 2), (1, 3), (3, 4), (4, 2), (2, 5)])
    )
    dots = "".join(f"<circle style='--d:{i * 0.3}s' cx='{x}' cy='{y}' r='{9 if i == 0 else 6}'/><text style='--d:{i * 0.3}s' x='{x + 13}' y='{y - 9}'>{name}</text>" for i, (name, x, y) in enumerate(stars))
    return f"<div class='demo dark'><svg class='map' viewBox='0 0 400 320'>{lines}{dots}</svg></div>"


# Companies around the radar: name, left %, top %, and when the beam reaches them (0 to 6 seconds)
RADAR = [("Stripe", 62, 16, 0.4), ("Spotify", 84, 38, 1.2), ("Figma", 78, 74, 2.1), ("Airbnb", 57, 87, 2.8), ("Notion", 30, 82, 3.4),
         ("Reddit", 14, 58, 4.3), ("Duolingo", 20, 24, 5.1), ("OpenAI", 41, 13, 5.7)]
RADAR_NAMES = [name for name, _, _, _ in RADAR]


def search_demo():
    # A minus delay means "start in the middle of the animation", so each logo lights up as the beam passes
    hits = "".join(logo(name, "hit").replace("<i ", f"<i style='left:{x}%;top:{y}%;--d:{late - 6}s' ") for name, x, y, late in RADAR)
    return f"<div class='demo dark'><div class='rings'></div><div class='beam'></div>{hits}<div class='you'>{STAR}</div></div>"


def match_demo():
    jobs = [("ML Engineer", "Great fit for a new grad", 80), ("Data Scientist", "Great fit, 1 skill missing", 75), ("Backend Engineer", "Stretch: asks for 2 years", 58), ("AI Researcher", "Not yet: asks for a PhD", 42)]
    rows = "".join(f"<div class='row r{i}'><b>{name}</b><em>{score}%</em><small>{why}</small></div>" for i, (name, why, score) in enumerate(jobs))
    return f"<div class='demo'><div class='sort'>{rows}</div></div>"


def tailor_demo():
    shield = icon("shield", 19)
    return (
        "<div class='demo'><div class='pad'><div class='was'>Worked on a model to predict customers leaving.</div>"
        "<div class='now'>Built a Python model that predicts which customers may leave.</div>"
        f"<div class='ok' style='--d:0s'>{shield} No new skills</div><div class='ok' style='--d:.35s'>{shield} No new numbers</div></div></div>"
    )


def apply_demo():
    return (
        "<div class='demo'><div class='hand'><div class='btn'>Submit application</div><div class='sent'>Sent by you, on the company's site</div></div>"
        "<svg class='arrow' viewBox='0 0 24 24'><path d='M4 2l15 11-7 1-3 7z' fill='#0F172A' stroke='#FFFFFF' stroke-width='1.5'/></svg></div>"
    )


STOPS = [
    ("We read it once", "Drop in a PDF, Word or text resume. We keep the words and throw the file away.", "Takes a few seconds", upload_demo),
    ("Your skills become stars", "Every skill we find joins your own constellation, and points to the roles it fits.", "Plain code, no AI", discover_demo),
    ("We look everywhere at once", "One search checks the open jobs at hundreds of tech companies.", "Refreshed every hour", search_demo),
    ("Best fit rises to the top", "Each job gets a skill score and a level check. You always see the reason.", "Same resume, same score", match_demo),
    ("One resume for one job", "Gemini rewords your resume for that job. Then our code checks every skill and number.", "AI writes, code checks", tailor_demo),
    ("You press the button", "Auto Apply can fill supported employer forms. Review before sending is the default. You can also download your documents and open the company’s application link.", "Always your choice", apply_demo),
]


def dust(seed, count):
    # Small stars scattered over the night part of the sky
    import random
    rng = random.Random(seed)
    spots = ", ".join(f"{rng.randint(0, 1700)}px {rng.randint(0, 2300)}px rgba(255,255,255,{rng.choice(['.9', '.6', '.4'])})" for _ in range(count))
    return f"<div class='dust' style='box-shadow:{spots};animation-delay:{seed}s'></div>"


def trip_html():
    stops = "".join(
        f"<div class='stop {'flip' if i % 2 else ''}'><div class='say'><b>{title}</b><p>{text}</p><small>{fact}</small></div><div class='pin'></div>{demo()}</div>"
        for i, (title, text, fact, demo) in enumerate(STOPS)
    )
    return (
        f"<div class='trip'>{dust(1, 90)}{dust(3, 90)}<div class='trip-top'><div class='trip-h'>Follow the star.<em>It knows the way.</em></div>"
        "<div class='trip-p'>Scroll down and travel with one resume, from upload to application.</div></div>"
        f"<svg class='road'><path class='plan'/><path class='done'/></svg>{stops}<div class='guide'>{STAR}</div></div>"
    )


LANES = [
    ("Your resume file", "resume.pdf", "", "Read once, then deleted"),
    ("Your email and phone", "you@email.com", "swap", "Hidden before Gemini reads anything"),
    ("Your resume's words", "Python, SQL...", "", "Saved in your private profile until you delete them"),
]


def lanes_html():
    lanes = "".join(
        f"<div class='lane'><b>{what}</b><div class='belt'><div class='parcel {extra}' style='animation-delay:-{i * 1.3}s'>{parcel}</div></div><span>{end}</span></div>"
        for i, (what, parcel, extra, end) in enumerate(LANES)
    )
    return (
        "<div class='fool-h' style='margin-top:6rem'>What happens to your data</div>"
        f"<div class='lanes'>{lanes}</div>"
        "<div class='kept'>We save your account details, your answers and your resume's words. You can delete them any time. "
        "AI features such as tailoring, writing letters, and drafting form answers may send resume text to Gemini.</div>"
    )
