import math
import html

WIDTH = 900
HEIGHT = 380
GOLDEN_ANGLE = 2.39996  # about 137.5 degrees, the angle sunflowers use for their seeds


def place_stars(count):
    # Spread the stars like seeds in a sunflower: even, natural, never in a boring grid
    points = []
    for i in range(count):
        distance = math.sqrt((i + 0.5) / count)
        angle = i * GOLDEN_ANGLE
        x = WIDTH / 2 + distance * (WIDTH / 2 - 90) * math.cos(angle)
        y = HEIGHT / 2 + distance * (HEIGHT / 2 - 40) * math.sin(angle)
        points.append((round(x), round(y)))
    return points


def connect_stars(points):
    # Join each star to the closest star placed before it, like a real constellation drawing
    lines = []
    for i in range(1, len(points)):
        x1, y1 = points[i]
        best_j = 0
        best_distance = None
        for j in range(i):
            x2, y2 = points[j]
            d = (x1 - x2) ** 2 + (y1 - y2) ** 2
            if best_distance is None or d < best_distance:
                best_distance = d
                best_j = j
        lines.append((points[i], points[best_j]))
    return lines


def skill_constellation_svg(skills, bright_skills=()):
    # skills: list of skill names · bright_skills: the ones to show as big golden stars
    skills = list(skills)
    if not skills:
        return ""

    points = place_stars(len(skills))
    parts = [
        f"<svg viewBox='0 0 {WIDTH} {HEIGHT}' width='100%' xmlns='http://www.w3.org/2000/svg' role='img' aria-label='Your skill constellation'>",
        "<defs><radialGradient id='glowStar'><stop offset='0%' stop-color='#FFFFFF'/>"
        "<stop offset='40%' stop-color='#FFE08A'/><stop offset='100%' stop-color='#FFC94D' stop-opacity='0'/></radialGradient></defs>",
        f"<rect width='{WIDTH}' height='{HEIGHT}' rx='24' fill='#0A0F2C'/>",
    ]

    for (x1, y1), (x2, y2) in connect_stars(points):
        parts.append(f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='#7C8CFF' stroke-opacity='0.35' stroke-width='1.2'/>")

    for i, (skill, (x, y)) in enumerate(zip(skills, points)):
        name = html.escape(skill)
        delay = (i % 5) * 0.7
        if skill in bright_skills:
            parts.append(f"<circle cx='{x}' cy='{y}' r='14' fill='url(#glowStar)'>"
                         f"<animate attributeName='opacity' values='1;0.5;1' dur='4s' begin='{delay}s' repeatCount='indefinite'/></circle>")
            parts.append(f"<circle cx='{x}' cy='{y}' r='3.5' fill='#FFFFFF'/>")
            parts.append(f"<text x='{x + 12}' y='{y - 10}' fill='#FFE08A' font-size='14' font-family='sans-serif'>{name}</text>")
        else:
            parts.append(f"<circle cx='{x}' cy='{y}' r='2.5' fill='#DCE6FF'>"
                         f"<animate attributeName='opacity' values='1;0.4;1' dur='5s' begin='{delay}s' repeatCount='indefinite'/></circle>")
            parts.append(f"<text x='{x + 8}' y='{y - 6}' fill='#B8BCD0' font-size='12' font-family='sans-serif'>{name}</text>")

    parts.append("</svg>")
    return "".join(parts)