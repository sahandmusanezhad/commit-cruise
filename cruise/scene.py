"""The picture: a car that stays where it is, and a year that goes past it.

Every week is a building. The more it held, the taller it is; each column of its windows is a day, with more of them lit
the busier the day. A week with nothing in it is open country. The strip along the bottom shows the whole year at once,
and a pin on it marks the part the car is driving through.
"""
import random
from collections import namedtuple
from html import escape

from . import car, letters, night
from .draw import glow, gradient, num, rects
from .letters import HEADLINE, LABEL, fit, plain, width

W, H = 1280, 560
STREET, ROAD, ROUTE = 436, 500, 536         # where the buildings stand, where the road ends, and the line the small year stands on
WEEK, BEFORE, AFTER = 66, 560, 180          # the width of a week, and the open country before and after the year
LAP = 40                                    # seconds for the year and the country around it
CAR_X, CAR = 118, .335                      # the car's place, and its scale
NOSE = CAR_X + 890 * CAR
AHEAD = 880                                 # where the busiest week stands when the picture opens: most people see only the start
LEFT, RIGHT = 40, W - 40

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
FACTS = ("streak", "pull-requests", "stars", "followers", "languages")          # what can be left out
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

Tower = namedtuple("Tower", "width height rows lit dark roof wall light")


def tower(week, most, busiest):
    """One week as a building; `most` is the busiest week's figure and `busiest` the busiest day's.

    Its shape comes from its date alone, so a week keeps its building for as long as it is in the picture.
    """
    rng = random.Random(week.start)
    pitch = rng.choice((6, 7, 7, 8))
    # the root keeps one huge week from flattening the rest, and a year of one or two contributions gets a house, not a tower
    w, h = 7 * pitch + 6, round(34 + 158 * (week.total / most) ** .55 * min(1, .3 + most / 30))
    rows = (h - 10) // 12
    lit, dark = [], []
    for day in range(7):
        c = week.days[day] if day < len(week.days) else 0
        on = rng.sample(range(rows), max(1, round(rows * (c / max(busiest, 5)) ** .5))) if c else ()
        for row in range(rows):
            (lit if row in on else dark).append((day, row))
    roof, style = "", rng.random()
    if h > 90 and style < .35:                                                  # stepped, like the old skyscrapers
        roof = f"H{num(w * .16)}V-12H{num(w * .34)}V-22H{num(w * .66)}V-12H{num(w * .84)}V0"
    elif h > 60 and style < .6:                                                 # a water tank
        roof = f"H{num(w * .58)}V-13H{num(w * .86)}V0"
    elif h > 60 and style < .8:                                                 # a mast
        roof = f"H{num(w * .3)}V-7H{num(w * .33)}V-30H{num(w * .36)}V-7H{num(w * .7)}V0"
    return Tower(w, h, rows, lit, dark, roof, rng.choice(("#0B1030", "#10153A", "#0D1234", "#131942")), rng.choice((night.AMBER, "#FFD28A", night.AMBER, night.PALE)))


def _building(t, x):
    pitch = (t.width - 6) // 7

    def panes(cells):
        return rects((4 + day * pitch, 9 + row * 12, pitch - 2, 7) for day, row in cells)
    return (f'<g transform="translate({num(x)} {STREET - t.height})"><path d="M0 {t.height}V0{t.roof}H{t.width}V{t.height}Z" fill="{t.wall}"/>'
            f'<path d="{panes(t.dark)}" fill="{night.DARK}"/><path d="{panes(t.lit)}" fill="{t.light}"/></g>')


def _trees(rng, spots):
    d = []
    for x in spots:
        k = rng.uniform(.7, 1.4)
        d.append(f"M{num(x)} {STREET}v{num(-9 * k)}h{num(-11 * k)}l{num(7 * k)} {num(-14 * k)}h{num(-4 * k)}l{num(8 * k)} {num(-17 * k)}"
                 f"l{num(8 * k)} {num(17 * k)}h{num(-4 * k)}l{num(7 * k)} {num(14 * k)}h{num(-11 * k)}z")
    return f'<path d="{"".join(d)}" fill="#141A44"/>'


def _lamp(x):
    lx, ly = num(x + 42), STREET - 126
    return (f'<path d="M{num(x)} {STREET + 3}V{ly + 10}q0 -12 12 -12h26" stroke="{night.INK}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<circle cx="{lx}" cy="{ly}" r="46" fill="url(#lamp)"/><ellipse cx="{lx}" cy="{ly}" rx="11" ry="3" fill="#FFF3D2"/>'
            f'<ellipse cx="{lx}" cy="{STREET + 34}" rx="120" ry="17" fill="url(#pool)"/>')


def _sign(text, words, size, x, foot, legs, colour, pad, apart=None):
    """A board on two legs `apart`, centred on x and standing on `foot`: (its left edge, its right edge, itself)."""
    w, h = width(LABEL, words, size) + 2 * pad, size * 1.42
    top, leg = foot - legs - h, (apart or w * .56) / 2
    return x - w / 2, x + w / 2, (
        f'<path d="M{num(x - leg)} {num(foot)}v{-legs}M{num(x + leg)} {num(foot)}v{-legs}" stroke="{night.INK}" stroke-width="3.4"/>'
        f'<rect x="{num(x - w / 2)}" y="{num(top)}" width="{num(w)}" height="{num(h)}" rx="5" fill="#0A0E2B"/>'
        f'<rect x="{num(x - w / 2 + 4)}" y="{num(top + 4)}" width="{num(w - 8)}" height="{num(h - 8)}" rx="3" stroke="{colour}" stroke-width="1.8"/>'
        + text.write(LABEL, words, size, x, top + h * .715, night.PALE, middle=True))


def _strip(text, year, colour, length, busiest_week):
    """The country and the city that go past, twice over at the seam, so that one lap runs into the next."""
    most, busiest_day = busiest_week.total if busiest_week else 1, max((max(w.days) for w in year.weeks), default=1) or 1
    behind, front, month = [], [], None                                         # (left edge, drawing): the front is signs and lamps
    room = 2 * (BEFORE - BEFORE * .57) - 80
    welcome = plain(f"@{year.login}'s year")
    signs = [_sign(text, welcome, fit(LABEL, welcome, 34, room), BEFORE * .57, STREET + 2, 62, colour, 24)]
    rng = random.Random(53)
    spots = [rng.uniform(12, BEFORE - 20) for _ in range(9)] + [rng.uniform(length - AFTER + 14, length - 12) for _ in range(4)]
    behind += [(x - 16, _trees(rng, [x])) for x in spots]
    for i, week in enumerate(year.weeks):
        x = BEFORE + i * WEEK
        if week.total:
            t = tower(week, most, busiest_day)
            if week is busiest_week:
                t = t._replace(roof="")                                         # its sign stands there
            left = x + (WEEK - t.width) // 2
            behind.append((left, _building(t, left)))
            if week is busiest_week:
                cx, top = left + t.width / 2, STREET - t.height
                signs.append(_sign(text, f"Busiest week: {most:,}", 27, cx, top, 14, night.AMBER, 17, apart=t.width * .6))
                front.append((cx - 16, f'<circle class="bea" cx="{num(cx)}" cy="{top - 66}" r="16" fill="url(#beacon)"/><circle cx="{num(cx)}" cy="{top - 66}" r="3.2" fill="#FF7A66"/>'))
        else:
            rng = random.Random(week.start)
            behind.append((x - 8, _trees(rng, [rng.uniform(x + 8, x + WEEK - 8) for _ in range(rng.randrange(1, 4))])))
        if month and week.start[:7] != month:
            signs.append(_sign(text, MONTHS[int(week.start[5:7]) - 1], 21, x, STREET + 2, 26, "#8FA0E8", 12))
        month = week.start[:7]
    # a lamp every 420 or so, each a step further on when it would stand behind a sign
    count = round(length / 420)
    for k in range(count):
        x = 60 + k * length / count
        while any(left < x + 46 and x - 4 < right for left, right, _ in signs):
            x += 12
        front.insert(0, (x - 4, _lamp(x)))
    front += [(left, drawing) for left, _, drawing in signs]

    o = []
    for name, things in (("behind", behind), ("front", front)):                 # what stands in the first W is seen again as the lap ends
        o.append(f'<g id="{name}">{"".join(d for x, d in things if x < W)}</g>{"".join(d for x, d in things if x >= W)}<use href="#{name}" x="{num(length)}"/>')
    dash = length / round(length / 120)
    o.append(f'<path d="M0 {STREET + 37}H{num(length + W)}" stroke="{night.PAPER}" stroke-opacity=".5" stroke-width="3" stroke-dasharray="{num(dash * .47, 2)} {num(dash * .53, 2)}"/>')
    return "".join(o)


def _route(text, year, colour, most):
    """The whole year at a glance, along the bottom, and the pin that keeps the car's place in it."""
    step = (RIGHT - LEFT) / max(len(year.weeks), 1)
    bars, names, month, last = [], [], None, LEFT - 99
    for i, week in enumerate(year.weeks):
        x = LEFT + i * step
        if week.total:
            h = 3 + 21 * (week.total / most) ** .55
            bars.append((x + step * .19, ROUTE - h, min(step, 60) * .62, h))
        if month and week.start[:7] != month and x - last > 50 and x < RIGHT - 30:
            names.append(text.write(LABEL, MONTHS[int(week.start[5:7]) - 1][:3], 19, x, 555, "#A9A6CC"))
            last = x
        month = week.start[:7]
    return (f'<rect y="{ROAD}" width="{W}" height="{H - ROAD}" fill="#070A1F"/><path d="M{LEFT} {ROUTE}H{RIGHT}" stroke="#2A3166" stroke-width="1.6"/>'
            f'<path d="{rects(bars)}" fill="{night.AMBER}"/>{"".join(names)}'
            f'<g class="pin"><circle r="15" cy="{ROUTE - 15}" fill="url(#lamp)"/><path d="M0 {ROUTE - 28}V{ROUTE + 2}" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>'
            f'<circle cy="{ROUTE - 28}" r="4.6" fill="{colour}" stroke="#fff" stroke-width="1.6"/></g>')


def _count(n, thing):
    return f"{n:,} {thing}" if n == 1 else f"{n:,} {thing}s"


def facts(year, hide=()):
    """The lines beside the headline: only what there is to say."""
    first = [_count(year.active, "active day")] if year.active else []
    if "streak" not in hide and year.longest > 1:
        if year.current < 2:
            first.append(f"{year.longest:,} days in a row at best")
        else:
            first.append(f"{year.current:,} days in a row right now, " + ("the best yet" if year.current == year.longest else f"{year.longest:,} at best"))
    more = [_count(n, thing) for name, n, thing in (("pull-requests", year.pull_requests, "pull request"), ("stars", year.stars, "star"),
                                                    ("followers", year.followers, "follower")) if n and name not in hide]
    shares = [f"{plain(name)} {round(100 * share)}%" for name, share in year.languages]
    return [", ".join(line) for line in (first, more, shares if len(shares) > 1 and "languages" not in hide else ()) if line]


def _headline(text, year, hide):
    """The year in one figure and the facts beside it: (the drawing, the boxes its lines fill)."""
    total = f"{year.total:,}"
    size = fit(HEADLINE, total, 150, 480)
    x = 40 + width(HEADLINE, total, size) + 24
    lines = [(HEADLINE, total, size, 38, 150, night.PAPER),
             (LABEL, f"{'contribution' if year.total == 1 else 'contributions'} in the last 12 months", 35, x, 70, night.PAPER)]
    lines += [(LABEL, line, fit(LABEL, line, 26, RIGHT - x), x, 106 + i * 31, night.SOFT) for i, line in enumerate(facts(year, hide))]
    boxes = [(left - 6, y - size * .85, left + width(face, words, size) + 6, y + size * .3) for face, words, size, left, y, _ in lines]
    return "".join(text.write(*line) for line in lines), boxes


def _described(year, busiest_week):
    if not year.total:
        return "No contributions in the last 12 months yet: a car on an open road towards a snowy mountain at dusk."
    return (f"{_count(year.total, 'contribution')} in the last 12 months, on {_count(year.active, 'day')}. A car drives past the year at dusk: every week is a building, "
            f"taller the more it held, and weeks with nothing are open country. The busiest week had {busiest_week.total:,}.")


def draw(year, colour=car.RED, hide=()):
    """The picture of a Year as SVG, with a car of the given colour (#RRGGBB)."""
    text = letters.Letters()
    busiest_week = max(year.weeks, key=lambda w: w.total, default=None)
    if busiest_week and not busiest_week.total:
        busiest_week = None
    most = busiest_week.total if busiest_week else 1
    length = BEFORE + WEEK * len(year.weeks) + AFTER
    length += max(0, 2 * W - length)                                            # a calendar of a week or two still fills the road
    opens = max(0, BEFORE + year.weeks.index(busiest_week) * WEEK - AHEAD) if busiest_week else 0

    headline, boxes = _headline(text, year, hide)
    # the pin runs while the car's nose is between the first week and the end of the last
    begins, ends = (BEFORE - NOSE) / length, (BEFORE - NOSE + WEEK * len(year.weeks)) / length
    pin = LEFT + (RIGHT - LEFT) * max(0, min(1, (opens / length - begins) / max(ends - begins, .01)))
    delay = f"{-opens / length * LAP:.2f}s"
    css = (f":root{{--turn:{car.ROUND * CAR * LAP / length:.3f}s}}" + night.CSS + car.CSS
           + f".year{{transform:translateX({num(-opens)}px);animation:year {LAP}s linear {delay} infinite}}@keyframes year{{to{{transform:translateX(-{num(length)}px)}}from{{transform:none}}}}"
           + f".pin{{transform:translateX({num(pin)}px);animation:pin {LAP}s linear {delay} infinite}}@keyframes pin{{0%{{transform:translateX({LEFT}px);opacity:0}}"
             f"{100 * begins:.2f}%{{transform:translateX({LEFT}px);opacity:1}}{100 * ends:.2f}%{{transform:translateX({RIGHT}px);opacity:1}}100%{{transform:translateX({RIGHT}px);opacity:0}}}}"
           + ".hills{animation:hills 190s linear infinite}@keyframes hills{to{transform:translateX(-1700px)}}"
             ".city{animation:city 62s linear infinite}@keyframes city{to{transform:translateX(-1500px)}}")
    body = (f'<rect width="{W}" height="{H}" fill="url(#sky)"/>{night.stars(W, 230, 90, boxes)}<ellipse cx="820" cy="{STREET - 30}" rx="760" ry="270" fill="url(#sun)"/>'
            f'<g class="hills"><g id="mountain">{night.mountain(1010, 178, STREET + 2, 640)}</g><use href="#mountain" x="1700"/></g>'
            f'<g class="city"><g id="far">{night.far_city(1500, STREET + 1, 16, 92)}</g><use href="#far" x="1500"/></g>'
            f'<rect y="{STREET}" width="{W}" height="{H - STREET}" fill="#171A3A"/><path d="M0 {STREET + 2}H{W}" stroke="#FF9A6B" stroke-opacity=".5" stroke-width="2.4"/>'
            f'<g class="year">{_strip(text, year, colour, length, busiest_week)}</g>'
            f'<g class="bob"><g transform="translate({CAR_X} {num(ROAD - 9 - 232 * CAR)}) scale({CAR})">{car.car(colour)}</g></g>'
            + _route(text, year, colour, most) + headline)
    defs = (f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>' + text.defs() + gradient("sky", 0, STREET + 8, night.SKY) + glow("sun", "#FFB066", .6)
            + glow("beacon", "#FF4030", .9) + glow("lamp", "#FFC27A", .8, "#FFF0CF") + glow("pool", "#FFB266", .42) + car.defs(colour))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(year.login)}\'s year on GitHub</title><desc id="desc">{escape(_described(year, busiest_week))}</desc>'
            f'<style>{css}{STILL}</style><defs>{defs}</defs><g clip-path="url(#frame)">{body}</g></svg>\n')
