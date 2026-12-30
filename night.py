"""The night sky behind the questions: our own painted picture, with real constellations that light up."""
import base64
from functools import lru_cache

# Each constellation: name, stars (x, y, size), and which stars are joined. Positions copy their true shapes
SKY = [
    ("crux", "Crux", "0 0 80 96", [(40, 8, 3), (46, 84, 4), (14, 44, 3.6), (66, 36, 2.6)], [(0, 1), (2, 3)]),
    ("cassiopeia", "Cassiopeia", "0 0 104 76", [(92, 28, 3.2), (70, 60, 3.4), (50, 38, 3.4), (28, 54, 3), (8, 26, 2.6)], [(0, 1), (1, 2), (2, 3), (3, 4)]),
    ("orion", "Orion", "0 0 92 100", [(20, 12, 4.4), (62, 18, 3.4), (50, 44, 3), (43, 48, 3), (36, 52, 3), (28, 88, 3.2), (70, 84, 4.6)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (4, 5), (2, 6), (5, 6)]),
    ("scorpius", "Scorpius", "0 0 96 96", [(78, 8, 3), (84, 18, 3.2), (84, 30, 3), (64, 34, 4.6), (54, 48, 3), (48, 62, 3), (46, 76, 2.8), (36, 84, 2.8), (22, 82, 3), (14, 72, 2.8), (18, 62, 3.4)],
     [(0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 9), (9, 10)]),
    ("dipper", "Ursa Major", "-68 -2 176 118", [(-12, 5, 3.2), (-22, 27, 3.2), (-30, 41, 3.4), (-38, 56, 2.6), (-58, 60, 3), (-60, 88, 3.2), (-36, 90, 3.6)],
     [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)]),
]
RED = {("orion", 0), ("scorpius", 3)}  # Betelgeuse and Antares really are red stars
COUNT = sum(len(stars) for _, _, _, stars, _ in SKY)

NIGHT_CSS = """
.night-bg { position: fixed; inset: 0; z-index: 0; pointer-events: none; background: #070B1E center bottom / cover no-repeat; }
.night-stars { position: absolute; left: 0; right: 0; top: 4.4rem; height: 16vh; padding: 0 5vw; display: flex; justify-content: space-between; z-index: 0; pointer-events: none; }
.night-stars svg { height: 100%; width: auto; overflow: visible; }
.night-stars line { stroke: #9CC4FF; stroke-opacity: 0.3; stroke-width: 1.1; transition: stroke-opacity 1.2s; }
.night-stars line.lit { stroke-opacity: 0.85; filter: drop-shadow(0 0 2px #60A5FA); }
.night-stars circle { fill: #DCEBFF; opacity: 0.55; transition: opacity 1s; }
.night-stars circle.lit { opacity: 1; filter: drop-shadow(0 0 3px #7DB7FF) drop-shadow(0 0 7px #3B82F6); }
.night-stars circle.red.lit { fill: #FF9B78; filter: drop-shadow(0 0 3px #FF6B3D) drop-shadow(0 0 8px #FF6B3D); }
.night-stars text { fill: #C6DBFF; font: 500 9px 'Inter', sans-serif; opacity: 0.75; transition: opacity 1s; }
.night-stars text.lit { opacity: 1; }
.night-stars .point { stroke-dasharray: 2 4; }
.night-stars .north { fill: #FFF3C4; opacity: 0.5; transition: all 1.4s; transform-origin: 84px 100px; }
.night-stars .north.lit { opacity: 1; transform: scale(1.7); filter: drop-shadow(0 0 5px #FCD34D) drop-shadow(0 0 14px #FCD34D); }
.night-stars svg:nth-child(2) { transform: translateY(16%); } .night-stars svg:nth-child(4) { transform: translateY(12%); }
@media (max-width: 700px) { .night-stars { height: 13vh; } .sky-cassiopeia, .sky-crux { display: none; } }
"""


@lru_cache
def picture():
    with open("assets/night_sky.jpg", "rb") as file:
        return base64.b64encode(file.read()).decode()


def background_html():
    return f"<style>{NIGHT_CSS} .night-bg {{ background-image: url(data:image/jpeg;base64,{picture()}); }}</style><div class='night-bg'></div>"


def constellations_html(progress):
    # progress goes from 0 to 1. More answers = more stars lit. The North Star lights up last
    lit = round(progress * COUNT)
    html, number = [], 0
    for name, title, box, stars, joins in SKY:
        on = [number + i < lit for i in range(len(stars))]
        number += len(stars)
        lines = "".join(f"<line class='{'lit' if on[a] and on[b] else ''}' x1='{stars[a][0]}' y1='{stars[a][1]}' x2='{stars[b][0]}' y2='{stars[b][1]}'/>" for a, b in joins)
        dots = "".join(f"<circle class='{'lit' if on[i] else ''}{' red' if (name, i) in RED else ''}' cx='{x}' cy='{y}' r='{size * 0.62}'/>" for i, (x, y, size) in enumerate(stars))
        left, top, width, height = map(float, box.split())
        extra = ""
        if name == "dipper":
            # The two end stars of the Big Dipper point to Polaris, the North Star. In Indian stories it is Dhruva
            state = "lit" if progress >= 1 else ""
            extra = (f"<line class='point {state}' x1='-36' y1='90' x2='76' y2='99.4'/><path class='north {state}' d='M84 92 85.6 98.4 92 100 85.6 101.6 84 108 82.4 101.6 76 100 82.4 98.4z'/>"
                     f"<text class='{state}' x='84' y='84' text-anchor='middle'>Dhruva, the North Star</text>")
            left, width = -68, 70
        html.append(f"<svg class='sky-{name}' viewBox='{box}'>{lines}{dots}{extra}<text class='{'lit' if all(on) else ''}' x='{left + width / 2}' y='{top + height + 9}' text-anchor='middle'>{title}</text></svg>")
    return f"<div class='night-stars' aria-hidden='true'>{''.join(reversed(html))}</div>"
