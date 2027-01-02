"""The front of the shop: everything a visitor sees on Home before signing in."""
from icons import icon
from gate import trails_html
from theme import image_html
from logos import logo
from roles import ROLES
from skills import SKILLS

STAR = "<svg viewBox='0 0 64 64'><path fill='#FDE68A' d='M32 0 35.5 28.5 64 32 35.5 35.5 32 64 28.5 35.5 0 32 28.5 28.5z'/></svg>"

LANDING_CSS = """
<style>
[data-testid="stMain"] { overflow-x: hidden; }
.wide { width: var(--page); margin-left: calc(50% - var(--page) / 2); }

/* ---------- 1. Welcome: words on the left, a laptop with a profile and moving job cards on the right ---------- */
.hello { --px: 71%; --py: 47%; --k: 0.82; position: relative; overflow: hidden; height: 740px; border-radius: 34px; width: calc(var(--page) - 2.4rem); margin-left: calc(50% - var(--page) / 2 + 1.2rem); color: #FFFFFF;
    background: radial-gradient(circle at var(--px) var(--py), #4F46E5 0%, #2E2A78 30%, #17143A 60%, #0B0A20 92%); }
.hello .wheel { position: absolute; left: var(--px); top: var(--py); width: 1700px; height: 1700px; margin: -850px 0 0 -850px; animation: turn 240s linear infinite, wake 2s ease-out both; }
.hello .wheel circle { fill: none; stroke-linecap: round; }
.hello-in { position: absolute; left: calc(clamp(1rem, 4vw, 5rem) - 1.2rem + 1.6vw); bottom: 232px; width: 39vw; }
.hello-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.6rem, 5.4vw, 4.9rem); font-weight: 700; line-height: 1.03; letter-spacing: -0.02em; animation: rise 0.8s ease-out 0.1s both; }
.hello-h em { display: block; font-style: normal; color: #FCD34D; }
.hello-p { font-size: 1.15rem; line-height: 1.6; color: #D6DAFE; max-width: 480px; margin-top: 1.2rem; animation: rise 0.8s ease-out 0.3s both; }
.st-key-hello_buttons { position: relative; z-index: 2; margin-top: -200px; margin-bottom: 135px; width: var(--page) !important; max-width: none; margin-left: calc(50% - var(--page) / 2); padding-left: calc(clamp(1rem, 4vw, 5rem) + 1.6vw); }
.st-key-hello_buttons button { min-height: 3.3rem; border-radius: 999px; padding: 0 2rem; font-size: 1.05rem; }
.st-key-hello_start button { background: #FCD34D; border-color: #FCD34D; color: #1E1B4B; }
.st-key-hello_start button:hover { background: #FDE68A; border-color: #FDE68A; color: #1E1B4B; }
.st-key-hello_how button { background: rgba(255, 255, 255, 0.1); border-color: rgba(255, 255, 255, 0.4); color: #FFFFFF; }
.st-key-hello_how button:hover { background: rgba(255, 255, 255, 0.2); border-color: #FFFFFF; color: #FFFFFF; }

/* The laptop. It is drawn 700 x 446, then made bigger or smaller with --k */
.seat, .fly { width: calc(700px * var(--k)); height: calc(446px * var(--k)); }
.seat { position: absolute; left: calc(var(--px) - 350px * var(--k)); top: calc(var(--py) - 223px * var(--k)); }
.mac { width: 700px; height: 446px; transform: scale(var(--k)); transform-origin: 0 0; text-align: left; color: #0F172A; perspective: 1500px; }
.lid { position: relative; width: 640px; height: 424px; margin: 0 auto; background: #0B0B12; border-radius: 20px 20px 4px 4px; box-shadow: 0 0 0 2px #8A8FA3, 0 40px 80px -30px rgba(0, 0, 0, 0.7); transform-origin: bottom center; animation: open 1.4s cubic-bezier(.2, .8, .3, 1) both; }
.lid::before { content: ''; position: absolute; left: 50%; top: 5px; width: 5px; height: 5px; margin-left: -2px; border-radius: 50%; background: #3B3F55; z-index: 2; }
.base { position: relative; width: 700px; height: 20px; background: linear-gradient(#E3E6EE, #A9AEC0); border-radius: 3px 3px 16px 16px; }
.base::before { content: ''; position: absolute; left: 50%; top: 0; width: 110px; height: 8px; margin-left: -55px; background: #B9BDCC; border-radius: 0 0 9px 9px; }
.glass { position: absolute; left: 14px; right: 14px; top: 15px; bottom: 9px; border-radius: 8px 8px 2px 2px; overflow: hidden; background: #FBFAF7; display: grid; grid-template-columns: 196px 1fr; }
.me { background: linear-gradient(170deg, #2E2A78, #17143A); color: #FFFFFF; padding: 1.3rem 1.1rem; display: flex; flex-direction: column; }
.me .top { display: flex; align-items: center; gap: 0.4rem; font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 1rem; }
.me .top svg { width: 19px; height: 19px; }
.me .pic { width: 96px !important; height: 96px !important; border-radius: 50%; margin: 1.2rem 0 0.8rem; background: #FCD34D; color: #1E1B4B; display: flex; align-items: center; justify-content: center; font-family: 'Fraunces', Georgia, serif; font-weight: 700; font-size: 2rem; object-fit: cover !important; box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.16); }
.me b { font-size: 1.18rem; } .me small { color: #C7D2FE; font-size: 0.8rem; line-height: 1.45; margin-top: 0.2rem; }
.me .has { display: flex; flex-wrap: wrap; gap: 0.3rem; margin-top: auto; }
.me .has span { background: rgba(255, 255, 255, 0.14); border-radius: 999px; padding: 0.18rem 0.6rem; font-size: 0.72rem; font-weight: 500; }
.work { position: relative; overflow: hidden; background: #F1EFEA; }
.cards { position: absolute; inset: 40px 18px 76px; }
.note { position: absolute; right: 18px; top: 13px; color: #64748B; font-size: 0.74rem; font-weight: 500; }
.jc { position: absolute; inset: 0; border-radius: 20px; padding: 1.1rem 1.2rem; display: flex; flex-direction: column; opacity: 0; animation: up 30s infinite; animation-delay: var(--d); }
.jc.no { animation-name: down; }
.jc .pct { align-self: flex-start; background: #1E1B4B; color: #FFFFFF; border-radius: 999px; padding: 0.25rem 0.75rem; font-size: 0.8rem; font-weight: 600; }
.jc .lg { margin: auto 0; width: 84px; height: 84px; font-size: 2.4rem; box-shadow: 0 12px 26px -12px rgba(30, 27, 75, 0.4); }
.jc b { font-size: 1.2rem; line-height: 1.25; } .jc .at { color: #475569; font-size: 0.86rem; margin: 0.2rem 0 0.8rem; }
.jc .sk { display: flex; flex-wrap: wrap; gap: 0.35rem; } .jc .sk span { background: rgba(255, 255, 255, 0.8); border-radius: 999px; padding: 0.2rem 0.65rem; font-size: 0.76rem; }
.stamp { position: absolute; right: 1rem; top: 4.4rem; border: 3px solid currentColor; border-radius: 10px; padding: 0.15rem 0.6rem; font-weight: 800; font-size: 0.95rem; background: rgba(255, 255, 255, 0.85); transform: rotate(9deg); opacity: 0; animation: stamp 30s infinite; animation-delay: var(--d); }
.do { position: absolute; left: 18px; right: 18px; bottom: 18px; background: #1E1B4B; color: #FFFFFF; border-radius: 13px; text-align: center; padding: 0.75rem; font-weight: 600; font-size: 0.92rem; }

/* Every company's logo pops up around the laptop */
.pops { position: absolute; left: var(--px); top: var(--py); width: 0; height: 0; }
.pop { position: absolute; }
.pop .lg { position: absolute; width: 62px; height: 62px; margin: -31px 0 0 -31px; font-size: 1.5rem; box-shadow: 0 16px 34px -10px rgba(0, 0, 0, 0.7), 0 0 0 5px rgba(255, 255, 255, 0.14); opacity: 0; animation: pop 24s infinite; animation-delay: var(--d); }

/* ---------- 2. The two moving lines of companies ---------- */
.lines-h { text-align: center; font-family: 'Fraunces', Georgia, serif; font-size: clamp(1.6rem, 3vw, 2.3rem); font-weight: 700; color: #0F172A; margin: 2.5rem 0 1.6rem; }
.co-line { overflow: hidden; padding: 0.45rem 0; -webkit-mask-image: linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent); mask-image: linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent); }
.co-line > div { display: flex; width: max-content; animation: slide 60s linear infinite; }
.co-line.back-way > div { animation-direction: reverse; }
.co-line:hover > div { animation-play-state: paused; }
.co { display: flex; align-items: center; gap: 0.7rem; background: #FFFFFF; border: 1px solid #E7E5DF; border-radius: 18px; padding: 0.65rem 1.2rem 0.65rem 0.7rem; margin-right: 0.9rem; font-weight: 600; font-size: 1.05rem; color: #0F172A; white-space: nowrap; }
.lines-note { text-align: center; color: #64748B; font-size: 0.85rem; margin-top: 0.9rem; }

/* Numbers that count up */
.nums { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.5rem; margin: 5rem 0 1rem; }
.nums b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.6rem, 6vw, 4.4rem); line-height: 1; color: #4338CA; }
.nums span { display: block; color: #475569; margin-top: 0.6rem; line-height: 1.45; }

/* The score, drawn in front of you */
@property --fill { syntax: '<percentage>'; inherits: false; initial-value: 0%; }
.score-box { border-radius: 34px; background: radial-gradient(circle at 80% 20%, #4F46E5, #1E1B4B 60%, #14122F); color: #FFFFFF; padding: clamp(1.8rem, 5vw, 4rem); display: grid; grid-template-columns: 1.1fr 1fr; gap: 3rem; align-items: center; margin-top: 6rem; }
.score-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2rem, 4.2vw, 3.2rem); font-weight: 700; line-height: 1.08; }
.score-p { color: #D6DAFE; font-size: 1.08rem; line-height: 1.65; margin: 1rem 0 1.6rem; }
.need { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.need span { border-radius: 999px; padding: 0.4rem 0.95rem; font-weight: 600; font-size: 0.92rem; background: rgba(255, 255, 255, 0.12); color: #C7D2FE; animation: tickon 9s infinite; animation-delay: var(--d); }
.need .gap { animation-name: gapon; }
.ring { width: min(280px, 60vw); aspect-ratio: 1; border-radius: 50%; margin: auto; display: flex; align-items: center; justify-content: center; background: conic-gradient(#FCD34D var(--fill), rgba(255, 255, 255, 0.12) 0); animation: fill 9s infinite; }
.ring div { width: 78%; aspect-ratio: 1; border-radius: 50%; background: #1E1B4B; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.ring b { font-family: 'Fraunces', Georgia, serif; font-size: 3.6rem; line-height: 1; } .ring span { color: #C7D2FE; margin-top: 0.4rem; }

/* Try it: pick skills, see roles */
.try-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.1rem, 4.4vw, 3.4rem); font-weight: 700; line-height: 1.06; color: #0F172A; margin: 6rem 0 0.6rem; }
.try-p { color: #475569; font-size: 1.1rem; margin-bottom: 1.2rem; }
.st-key-try_box { background: #F1EFEA; border-radius: 28px; padding: 1.8rem; }
.role { display: grid; grid-template-columns: 1fr auto; gap: 0.3rem 1rem; background: #FFFFFF; border-radius: 18px; padding: 1.1rem 1.3rem; margin-bottom: 0.7rem; animation: rise 0.5s ease-out both; }
.role b { font-size: 1.1rem; } .role em { font-style: normal; font-weight: 700; color: #4338CA; }
.role .bar { grid-column: 1 / -1; height: 10px; border-radius: 10px; background: #E0E7FF; overflow: hidden; }
.role .bar i { display: block; height: 100%; border-radius: 10px; background: linear-gradient(90deg, #4338CA, #818CF8); animation: grow 0.9s ease-out both; }
.role small { grid-column: 1 / -1; color: #475569; }

/* Sections rise into place when you reach them */
.js-on .reveal { opacity: 0; transform: translateY(46px); transition: opacity 0.8s, transform 0.8s cubic-bezier(.2, .8, .3, 1); }
.js-on .reveal.seen { opacity: 1; transform: none; }

.scrolly { position: relative; }
.stick { position: sticky; top: 0; height: 100vh; }

/* ---------- 3. The tour: the big words and the laptop change while you scroll ---------- */
/* The laptop starts in the welcome and travels down with you. --go is 0 at the top and 1 when it has arrived */
.tour { height: 470vh; margin-top: -1rem; z-index: 3; pointer-events: none; --go: 1; }
.js-on .seat { visibility: hidden; }
.js-on .hello .pops { opacity: calc(1 - var(--go, 0) * 2.5); }
.fly { will-change: transform; }
.tour .big-words, .tour .why, .tour .back::before { opacity: calc((var(--go) - 0.7) * 3.4); }
.live { position: absolute; inset: 0; background: #F1EFEA; opacity: 0; transition: opacity 0.45s; }
.tour.flying .live { opacity: 1; }
.tour .stick { display: flex; align-items: center; justify-content: center; }
.tour-in { --k: 1; width: 94vw; display: flex; flex-direction: column; align-items: center; gap: 1.6rem; }
.big-words { display: flex; justify-content: center; gap: clamp(0.5rem, 2vw, 1.6rem); }
.big-words b { font-family: 'Fraunces', Georgia, serif; font-size: clamp(1rem, 3.4vw, 2.3rem); line-height: 1.1; color: #0F172A; opacity: 0.2; transition: opacity 0.5s, color 0.5s; }
.tour.s0 .l0, .tour.s1 .l1, .tour.s2 .l2, .tour.s3 .l3, .tour.s4 .l4 { opacity: 1; color: #4338CA; }
.why { position: relative; width: 100%; height: 130px; text-align: center; }
.why div { position: absolute; inset: 0; opacity: 0; transform: translateY(24px); transition: opacity 0.45s, transform 0.45s; }
.tour.s0 .y0, .tour.s1 .y1, .tour.s2 .y2, .tour.s3 .y3, .tour.s4 .y4 { opacity: 1; transform: none; }
.why small { color: #4338CA; font-weight: 600; font-size: 0.9rem; }
.why b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: clamp(1.4rem, 2.4vw, 2.1rem); line-height: 1.15; color: #0F172A; margin: 0.25rem 0 0.4rem; }
.why span { color: #475569; line-height: 1.6; }
.back { position: relative; }
.back::before { content: ''; position: absolute; inset: 9% -4% -3%; border-radius: 40px; background: linear-gradient(120deg, #C7D2FE, #A5B4FC 50%, #FDE68A); }
.fly { position: relative; }
.pane { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 1rem; background: #F1EFEA; opacity: 0; transform: translateY(40px); transition: opacity 0.5s, transform 0.6s; }
.pane.p1 { background: #1E1B4B; padding: 0; }
.tour.s0 .p0, .tour.s1 .p1, .tour.s2 .p2, .tour.s3 .p3, .tour.s4 .p4 { opacity: 1; transform: none; }
.paper { background: #FFFFFF; border-radius: 18px; padding: 1.5rem; width: min(360px, 100%); color: #0F172A; box-shadow: 0 18px 36px -18px rgba(30, 27, 75, 0.35); position: relative; overflow: hidden; }
.paper i { display: block; height: 9px; border-radius: 9px; background: #E2E8F0; margin: 0.75rem 0; }
.scan { position: absolute; left: 0; right: 0; height: 70px; top: 0; background: linear-gradient(180deg, transparent, rgba(67, 56, 202, 0.25)); border-bottom: 2px solid #4338CA; animation: scan 3s ease-in-out infinite; }
.sky-map { width: 100%; height: 100%; }
.sky-map text { fill: #E0E7FF; font-size: 13px; font-weight: 600; font-family: 'Inter', sans-serif; }
.sky-map line { stroke: #A5B4FC; stroke-opacity: 0.6; stroke-dasharray: 5 6; }
.sky-map circle { fill: #FDE68A; }
.fit { display: flex; justify-content: space-between; gap: 1rem; padding: 0.85rem 0; border-top: 1px solid #F1F5F9; }
.fit:first-of-type { border-top: 0; }
.fit small { display: block; color: #64748B; }
.fit em { font-style: normal; font-weight: 700; color: #4338CA; white-space: nowrap; }
.old { color: #64748B; text-decoration: line-through; line-height: 1.5; }
.new { background: #ECFDF5; border-radius: 12px; padding: 0.8rem 1rem; line-height: 1.5; margin: 0.8rem 0; }
.tick { display: flex; align-items: center; gap: 0.5rem; color: #047857; font-weight: 600; font-size: 0.95rem; }
.press { display: block; text-align: center; background: #4338CA; color: #FFFFFF; border-radius: 12px; padding: 0.8rem; font-weight: 600; margin-top: 1rem; }

/* ---------- 4. Who it's for ---------- */
.who-h { font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.1rem, 4.4vw, 3.4rem); font-weight: 700; line-height: 1.06; color: #0F172A; margin: 6rem 0 0.8rem; }
.who-p { color: #475569; font-size: 1.1rem; max-width: 600px; margin-bottom: 2rem; line-height: 1.6; }
.who { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.who div { border-radius: 24px; padding: 1.7rem; min-height: 190px; display: flex; flex-direction: column; justify-content: flex-end; transition: transform 0.3s; }
.who div:hover { transform: translateY(-6px); }
.who svg { margin-bottom: auto; }
.who b { font-size: 1.2rem; margin-top: 1.4rem; }
.who span { line-height: 1.55; margin-top: 0.35rem; }
.w-dark { background: #1E1B4B; color: #E0E7FF; } .w-gold { background: #FDE68A; color: #422006; }
.w-blue { background: #E0E7FF; color: #1E1B4B; } .w-plain { background: #F1EFEA; color: #1E293B; }

@keyframes open { from { transform: rotateX(-88deg); } }
@keyframes turn { to { rotate: 360deg; } }
@keyframes wake { from { opacity: 0; scale: 0.6; } }
/* Good fits fly up to the star, "not yet" jobs drop away */
@keyframes up { 0% { opacity: 0; transform: translateY(40px) scale(0.94); } 1.5%, 10% { opacity: 1; transform: none; } 12% { opacity: 0; transform: translate(60px, -330px) rotate(12deg) scale(0.7); } 100% { opacity: 0; } }
@keyframes down { 0% { opacity: 0; transform: translateY(40px) scale(0.94); } 1.5%, 10% { opacity: 1; transform: none; } 12% { opacity: 0; transform: translate(-60px, 330px) rotate(-12deg) scale(0.9); } 100% { opacity: 0; } }
@keyframes stamp { 0%, 3.5% { opacity: 0; transform: rotate(9deg) scale(1.9); } 4.5%, 12% { opacity: 1; transform: rotate(9deg); } 12.5%, 100% { opacity: 0; } }
@keyframes pop { 0% { opacity: 0; transform: scale(0); } 2% { opacity: 1; transform: scale(1.18); } 3%, 11% { opacity: 1; transform: scale(1); } 13%, 100% { opacity: 0; transform: scale(0.3) translateY(-26px); } }
@keyframes tickon { 0%, 4% { background: rgba(255, 255, 255, 0.12); color: #C7D2FE; } 8%, 78% { background: #D1FAE5; color: #065F46; } 90%, 100% { background: rgba(255, 255, 255, 0.12); color: #C7D2FE; } }
@keyframes gapon { 0%, 4% { background: rgba(255, 255, 255, 0.12); color: #C7D2FE; } 8%, 78% { background: #FEF3C7; color: #92400E; } 90%, 100% { background: rgba(255, 255, 255, 0.12); color: #C7D2FE; } }
@keyframes fill { 0%, 6% { --fill: 0%; } 34%, 88% { --fill: 80%; } 100% { --fill: 0%; } }
@keyframes grow { from { width: 0; } }
@keyframes rise { from { opacity: 0; transform: translateY(30px); } }
@keyframes slide { to { transform: translateX(-50%); } }
@keyframes scan { 0%, 100% { transform: translateY(-70px); } 50% { transform: translateY(250px); } }

@media (max-width: 1280px) and (min-width: 1101px) { .hello { --k: 0.76; } }
@media (max-height: 780px) { .tour-in { --k: 0.86; gap: 1.1rem; } }
/* Half-screen windows and smaller: words first, laptop below */
@media (max-width: 1100px) {
    .hello { --k: 0.95; --px: 50%; --py: 680px; height: 958px; }
    .hello-in { left: 0; width: 100%; padding: 0 1.4rem; bottom: auto; top: 2.6rem; text-align: center; }
    .hello-p { margin: 0.9rem auto 0; }
    .st-key-hello_buttons { margin-top: -653px; margin-bottom: 584px; padding: 0; justify-content: center; }
    .tour-in { --k: 0.95; }
}
@media (max-width: 760px) {
    .hello { --k: 0.5; --py: 527px; height: 712px; }
    .hello-in { top: 2.2rem; } .hello-p { font-size: 1.05rem; }
    .st-key-hello_buttons { margin-top: -427px; margin-bottom: 360px; }
    .st-key-hello_buttons button { padding: 0 1.3rem; }
    .tour-in { --k: 0.5; gap: 1.4rem; } .why { height: 170px; }
    .nums { grid-template-columns: 1fr; } .score-box { grid-template-columns: 1fr; gap: 2rem; }
    .pop .lg { width: 48px; height: 48px; margin: -24px 0 0 -24px; }
    .who { grid-template-columns: 1fr; } .who div { min-height: 150px; }
}
@media (prefers-reduced-motion: reduce) { .hello *, .co-line div, .scan, .need span, .role, .role i { animation: none !important; } .ring { animation: none; --fill: 80%; } .js-on .reveal { opacity: 1; transform: none; } .tour * { transition: none !important; } .fly *, .seat * { animation: none !important; } .jc:first-child, .jc:first-child .stamp { opacity: 1; } }
</style>
"""

# Watches the scroll: wakes up each .reveal section, counts the numbers up, and tells each .scrolly section which step (s0, s1, s2...) it is on. CSS does the rest
SCROLL_JS = """
<script>
(function () {
    const main = document.querySelector('[data-testid="stMain"]');
    if (!main) return;
    if (window.dhruvaScroll) main.removeEventListener('scroll', window.dhruvaScroll);
    document.documentElement.classList.add('js-on');
    // Moves the laptop from its place in the welcome to its place in the tour
    function flyLaptop() {
        const from = document.querySelector('.hello .seat'), tour = document.querySelector('.tour');
        if (!from || !tour) return;
        const seat = tour.querySelector('.back'), laptop = seat.querySelector('.fly');
        const way = tour.getBoundingClientRect().top + main.scrollTop;
        const go = Math.min(1, Math.max(0, main.scrollTop / way));
        const a = from.getBoundingClientRect(), b = seat.getBoundingClientRect();
        // offsetLeft/offsetTop don't notice animations, so the starting place is always steady
        const hello = from.parentElement.getBoundingClientRect();
        const ax = hello.left + from.offsetLeft + from.offsetWidth / 2, ay = hello.top + from.offsetTop + from.offsetHeight / 2;
        const left = 1 - go, big = (from.offsetWidth / laptop.offsetWidth) * left + go;
        laptop.style.transform = go === 1 ? '' : 'translate(' + (ax - b.left - b.width / 2) * left + 'px,' + (ay - b.top - b.height / 2) * left + 'px) rotate(' + 4 * Math.sin(Math.PI * go) + 'deg) scale(' + big + ')';
        tour.style.setProperty('--go', go);
        from.parentElement.style.setProperty('--go', go);
        tour.classList.toggle('flying', go < 0.82);
    }
    window.dhruvaScroll = function () {
        flyLaptop();
        document.querySelectorAll('.reveal:not(.seen)').forEach(function (part) {
            if (part.getBoundingClientRect().top > window.innerHeight * 0.88) return;
            part.classList.add('seen');
            part.querySelectorAll('.count').forEach(function (word) {
                const goal = parseInt(word.textContent, 10), begin = performance.now();
                (function tick(now) {
                    const done = Math.min(1, Math.max(0, (now - begin) / 1400));
                    word.textContent = Math.round(goal * (1 - Math.pow(1 - done, 3)));
                    if (done < 1) requestAnimationFrame(tick);
                })(begin);
            });
        });
        document.querySelectorAll('.scrolly').forEach(function (part) {
            const box = part.getBoundingClientRect();
            const done = Math.min(0.999, Math.max(0, -box.top / (box.height - window.innerHeight)));
            const step = 's' + Math.floor(done * 5);
            if (!part.classList.contains(step)) {
                part.classList.remove('s0', 's1', 's2', 's3', 's4');
                part.classList.add(step);
            }
        });
    };
    main.addEventListener('scroll', window.dhruvaScroll, { passive: true });
    if (window.dhruvaSize) window.removeEventListener('resize', window.dhruvaSize);
    window.dhruvaSize = window.dhruvaScroll;
    window.addEventListener('resize', window.dhruvaSize);
    [100, 600, 1500].forEach(function (wait) { setTimeout(window.dhruvaScroll, wait); });
    window.dhruvaScroll();
})();
</script>
"""

# The profile on the laptop's screen. Change your details here. Everyone can see this, so no phone number or email
ME = {
    "name": "Sahil Das", "letters": "SD", "photo": "assets/sahil.jpg",
    "about": "Machine Learning master's student, Stevens Institute of Technology",
    "skills": ["Python", "Machine Learning", "LLM apps", "Mathematics"],
}

# The logos shown on Home. Search uses the full list in companies.py
FEATURED = ("Stripe,SpaceX,Spotify,OpenAI,Airbnb,Snowflake,Figma,Databricks,DoorDash,Notion,Reddit,Discord,Roblox,Anthropic,Duolingo,"
            "Coinbase,Twitch,Waymo,Pinterest,GitLab,Epic Games,Cloudflare,Perplexity,HubSpot,Lyft,Okta,Dropbox,Riot Games,Zapier,"
            "Instacart,Block,Datadog,Docker,Palantir,Asana,Robinhood,Plaid,MongoDB,Twilio,Toast,Ramp,Tripadvisor,Vercel,Affirm,"
            "Elastic,SoFi,Replit,ElevenLabs").split(",")

# Real companies, example jobs: company, colour, match, role, place, skills, does it fit?
MOVING = [
    ("Stripe", "#E0E7FF", "80%", "Machine Learning Engineer", "Remote", ["Python", "PyTorch", "SQL"], True),
    ("Waymo", "#FEF3C7", "42%", "AI Researcher", "Mountain View", ["PhD asked", "5 years"], False),
    ("Spotify", "#D1FAE5", "75%", "Data Analyst", "New York", ["SQL", "Tableau", "Python"], True),
    ("Airbnb", "#FFE4E6", "71%", "Backend Engineer", "Remote", ["Java", "APIs", "Git"], True),
    ("Figma", "#F3E8FF", "78%", "Product Designer", "San Francisco", ["Figma", "Research"], True),
    ("Databricks", "#FFEDD5", "38%", "Staff Engineer", "Seattle", ["10 years asked"], False),
    ("Duolingo", "#ECFCCB", "82%", "Data Scientist", "Pittsburgh", ["Python", "Statistics"], True),
    ("Notion", "#F1EFEA", "69%", "Full-Stack Engineer", "New York", ["React", "Node.js"], True),
    ("Reddit", "#FFE4D6", "74%", "ML Engineer, Ads", "Remote", ["Python", "Spark", "SQL"], True),
    ("Discord", "#E0E7FF", "77%", "Security Engineer", "San Francisco", ["Linux", "Networks"], True),
]
# Where logos pop up: how far from the middle of the laptop, sideways and up or down
SPOTS = [(-235, -288), (-20, -300), (215, -285), (-190, 285), (45, 295), (250, 280)]


def moving_cards_html():
    cards = ""
    for i, (company, color, match, role, place, skills, fits) in enumerate(MOVING):
        chips = "".join(f"<span>{skill}</span>" for skill in skills)
        ink, answer = ("#047857", "GREAT FIT") if fits else ("#B45309", "NOT YET")
        cards += (
            f"<div class='jc {'' if fits else 'no'}' style='background:{color};--d:{i * 3}s;z-index:{len(MOVING) - i}'><span class='pct'>{match} match</span>"
            f"{logo(company)}<b>{role}</b><div class='at'>{company}, {place}</div><div class='sk'>{chips}</div>"
            f"<div class='stamp' style='color:{ink}'>{answer}</div></div>"
        )
    return cards


def laptop_html(screens=""):
    # Left side of the screen: the profile. Right side: the moving jobs, or the 5 steps of the tour
    picture = image_html(ME["photo"], ME["name"], "pic") or f"<div class='pic'>{ME['letters']}</div>"
    skills = "".join(f"<span>{skill}</span>" for skill in ME["skills"])
    live = f"<div class='live'><div class='note'>Example jobs</div><div class='cards'>{moving_cards_html()}</div><div class='do'>Tailor my resume</div></div>"
    if not screens:
        live = live.replace("class='live'", "class='live' style='opacity:1'")
    return (
        f"<div class='mac'><div class='lid'><div class='glass'><div class='me'><div class='top'>{STAR} Dhruva</div>{picture}"
        f"<b>{ME['name']}</b><small>{ME['about']}</small><div class='has'>{skills}</div></div>"
        f"<div class='work'>{screens}{live}</div></div></div><div class='base'></div></div>"
    )


def popping_logos_html():
    # 6 spots share all the companies, so every logo gets its turn
    spots = ""
    for s, (x, y) in enumerate(SPOTS):
        turns = FEATURED[s::len(SPOTS)]
        pictures = "".join(logo(name).replace("<i ", f"<i style='--d:{t * 3 + s * 0.5}s' ") for t, name in enumerate(turns))
        spots += f"<div class='pop' style='left:calc({x}px * var(--k));top:calc({y}px * var(--k))'>{pictures}</div>"
    return f"<div class='pops' aria-hidden='true'>{spots}</div>"


def hello_html():
    return (
        f"<div class='hello'>{trails_html()}<div class='hello-in'>"
        "<div class='hello-h'>Find the job <em>that fits you.</em></div>"
        "<div class='hello-p'>Dhruva searches live tech jobs, shows which ones fit your resume, and tailors it for each one.</div></div>"
        f"{popping_logos_html()}<div class='seat' aria-hidden='true'>{laptop_html()}</div></div>"
    )


def company_line_html():
    def line(names, extra=""):
        chips = "".join(f"<span class='co'>{logo(name)}{name}</span>" for name in names)
        return f"<div class='co-line wide {extra}'><div>{chips}{chips}</div></div>"

    half = len(FEATURED) // 2
    return (
        f"<div class='lines-h'>Hundreds of companies hiring. One search.</div>{line(FEATURED[:half])}{line(FEATURED[half:], 'back-way')}"
        "<div class='lines-note'>These are some of the companies whose public job boards we search. They aren't partners of Dhruva.</div>"
    )


def numbers_html():
    facts = [
        (len(SKILLS), "tech skills Dhruva can spot in your resume"),
        (len(ROLES), "tech roles it can match you to"), (5, "resume file types you can upload"),
    ]
    return "<div class='nums reveal'>" + "".join(f"<div><b class='count'>{number}</b><span>{text}</span></div>" for number, text in facts) + "</div>"


def score_html():
    need = [("Python", ""), ("SQL", ""), ("PyTorch", ""), ("Docker", ""), ("AWS", "gap")]
    chips = "".join(f"<span class='{kind}' style='--d:{i * 0.45}s'>{'Missing: ' if kind else ''}{name}</span>" for i, (name, kind) in enumerate(need))
    return (
        "<div class='score-box reveal'><div><div class='score-h'>A score you can check yourself</div>"
        "<div class='score-p'>This example job asks for five skills. The resume has four of them, so the score is 80%. "
        "Dhruva counts with plain code, and always shows you what's missing.</div>"
        f"<div class='need'>{chips}</div></div><div class='ring'><div><b>80%</b><span>4 of 5 skills</span></div></div></div>"
    )


TRY_SKILLS = ["Python", "SQL", "Machine Learning", "JavaScript", "React", "Java", "AWS", "Docker", "Linux", "Power BI", "Tableau", "Figma", "Statistics", "Git"]


def roles_html(suggestions):
    rows = ""
    for i, item in enumerate(suggestions):
        rows += (
            f"<div class='role' style='animation-delay:{i * 0.12}s'><b>{item['role']}</b><em>{len(item['have'])} of {len(item['have']) + len(item['to_learn'])} skills</em>"
            f"<div class='bar'><i style='width:{item['score']}%'></i></div><small>Learn next: {', '.join(item['to_learn'][:3]) or 'nothing, you have them all'}</small></div>"
        )
    return rows


LEGS = [
    ("Upload.", "Drop in your resume.", "PDF, Word or text. We read it once, then delete the file."),
    ("Discover.", "See your skills as stars.", "Your own constellation, and the roles it points to."),
    ("Match.", "Every job, ranked for you.", "A skill score and a level check, always with the reason."),
    ("Tailor.", "One resume for each job.", "Reworded for that job. Dhruva flags added skills and numbers for you to review."),
    ("Apply.", "You press the button.", "Review supported forms in Auto Apply or open the company’s application link."),
]


def tour_html():
    words = "".join(f"<b class='l{i}'>{word}</b>" for i, (word, _, _) in enumerate(LEGS))
    texts = "".join(f"<div class='y{i}'><small>{i + 1} of {len(LEGS)}</small><b>{title}</b><span>{text}</span></div>" for i, (_, title, text) in enumerate(LEGS))
    lines = "".join(f"<i style='width:{w}%'></i>" for w in (92, 78, 86, 60, 90, 72))
    skills = [("Python", 200, 75), ("SQL", 75, 150), ("PyTorch", 310, 140), ("Docker", 120, 290), ("Statistics", 235, 335), ("Git", 350, 245)]
    links = [(0, 1), (0, 2), (1, 3), (2, 4), (2, 5), (3, 4)]
    sky = "".join(f"<line x1='{skills[a][1]}' y1='{skills[a][2]}' x2='{skills[b][1]}' y2='{skills[b][2]}'/>" for a, b in links)
    sky += "".join(f"<circle cx='{x}' cy='{y}' r='{9 if i == 0 else 6}'/><text x='{x + 14}' y='{y - 10}'>{name}</text>" for i, (name, x, y) in enumerate(skills))
    panes = [
        f"<div class='paper'><b>resume.pdf</b>{lines}<div class='scan'></div></div>",
        f"<svg class='sky-map' viewBox='0 0 416 400'>{sky}</svg>",
        "<div class='paper'><div class='fit'><span><b>ML Engineer</b><small>Great fit for a new grad</small></span><em>80%</em></div>"
        "<div class='fit'><span><b>Data Scientist</b><small>Stretch: asks for 2 years</small></span><em>75%</em></div>"
        "<div class='fit'><span><b>AI Researcher</b><small>Not yet: asks for a PhD</small></span><em>42%</em></div></div>",
        "<div class='paper'><div class='old'>Worked on a model to predict customers leaving.</div>"
        "<div class='new'>Built a Python model that predicts which customers may leave.</div>"
        f"<div class='tick'>{icon('shield', 20)} No new skills. No new numbers.</div></div>",
        f"<div class='paper'><div class='tick'>{icon('shield', 20)} You read every line</div><i></i><i style='width:70%'></i><span class='press'>Apply on the company's site</span></div>",
    ]
    screens = "".join(f"<div class='pane p{i}'>{pane}</div>" for i, pane in enumerate(panes))
    return (
        "<div class='scrolly tour wide s0'><div class='stick'><div class='tour-in'>"
        f"<div class='big-words'>{words}</div><div class='back'><div class='fly' aria-hidden='true'>{laptop_html(screens)}</div></div><div class='why'>{texts}</div>"
        "</div></div></div>"
    )


WHO = [
    ("w-dark", "cap", "Looking for your first tech job", "Find roles that truly take new grads, not ones that hide \"3 years\" in the last line."),
    ("w-blue", "route", "Switching into tech", "See which of your skills already count, and which one to learn next."),
    ("w-gold", "sparkles", "Not sure which role is yours", "Upload once and Dhruva suggests roles from the skills you really have."),
    ("w-plain", "arrow", "Ready to move up", "Check your level against each job before you spend an evening applying."),
    ("w-gold", "star", "Coming back after a break", "Start from what you know. No judgement, only the jobs that fit today."),
    ("w-dark", "search", "Working while you search", "One search across hundreds of companies, instead of a late night of tabs."),
]


def who_html():
    cards = "".join(f"<div class='{color}'>{icon(name, 30)}<b>{title}</b><span>{text}</span></div>" for color, name, title, text in WHO)
    return (
        "<div class='who-h'>Wherever you're starting from</div>"
        "<div class='who-p'>Dhruva works for tech and IT jobs: software, data, AI, cloud, security, design and support.</div>"
        f"<div class='who reveal'>{cards}</div>"
    )
