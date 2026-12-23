"""The night the car drives through: its colours, the dusk sky, the mountain and the city far away."""
import random

from .draw import num, rects

PAPER, SOFT = "#F7EBDA", "#E3D3D8"              # text, and quieter text
AMBER, PALE = "#FFBE62", "#FFE7B8"              # windows
INK, DARK = "#070A1E", "#1D2450"                # posts and signs, and windows with nobody in
SKY = ((0, "#060A1E"), (.26, "#111A47"), (.50, "#3A2F6E"), (.68, "#8D4271"), (.82, "#E06A55"), (.93, "#FFAE66"), (1, "#FFC98A"))

CSS = (".tw{animation:tw 4.5s ease-in-out infinite}@keyframes tw{50%{opacity:.25}}"
       ".bea{animation:bea 2.2s ease-in-out infinite}@keyframes bea{0%,55%,100%{opacity:.15}20%{opacity:1}}")


def stars(w, h, count, words=()):
    """Stars down to a height, fainter towards the horizon, and none in the boxes with words, where they would pass for
    full stops. Every sixth one twinkles."""
    rng, o = random.Random(5), []
    for i in range(count):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.choice((.7, .9, 1.1, 1.5))
        if any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in words):
            continue
        twinkle = f' class="tw" style="animation-delay:-{num(rng.uniform(0, 5))}s"' if i % 6 == 0 else ""
        o.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{r}" fill-opacity="{num(.85 - y / h * .6, 2)}"{twinkle}/>')
    return f'<g fill="#fff">{"".join(o)}</g>'


def far_city(width, base, low, high):
    """A row of small buildings, so far away that they are one colour of haze, with a few lights on."""
    rng, walls, lights, x = random.Random(8), [], [], 0
    while x < width:
        w = min(rng.uniform(18, 46), width - x)
        h = low + (high - low) * rng.random() ** 1.7
        walls.append(f"M{num(x)} {num(base)}V{num(base - h)}H{num(x + w)}V{num(base)}Z")
        if w > 20 and rng.random() < .22:
            walls.append(f"M{num(x + w * .3)} {num(base - h)}v-{num(rng.uniform(5, 14))}h{num(w * .28)}V{num(base - h)}Z")
        lights += [(x + 3.5 + c * 6.4, base - h + 6 + r * 8.2, 2.6, 3.6)
                   for r in range(int((h - 6) // 8.2)) for c in range(int((w - 5) // 6.4)) if rng.random() < .16]
        x += w
    return f'<path d="{"".join(walls)}" fill="#3B2F66"/><path d="{rects(lights)}" fill="#FFC98A" fill-opacity=".5"/>'


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return tuple(x + (y - x) * t for x, y in zip(pa, pb))


def _coarse(colour):
    """The colour in steps of ten, so that facets close in tone share one path."""
    return "#" + "".join(f"{max(0, min(255, int(round(v / 10) * 10))):02X}" for v in colour)


# Mount Sahand, a volcano in the north-west of Iran: where along the massif each summit is, how high and how wide.
PEAKS = ((0, 1.0, .60), (-.20, .80, .34), (.19, .875, .30), (.44, .64, .40), (-.46, .60, .42), (.76, .34, .30), (-.80, .33, .28))


def mountain(cx, top, base, half):
    """The mountain as facets of terrain: a broad massif with snow on it, lit from the left."""
    rng, nx, nz = random.Random(5), 40, 9

    def ridge(u):
        return max(h * max(0.0, 1 - abs(u - c) / w) ** .92 for c, h, w in PEAKS) * .9 + .10 * max(0.0, 1 - abs(u) ** 1.7)

    # heights over a grid that runs from the ridge (z=0) down to the plain (z=1), with spurs between the valleys
    xs = [-1 + 2 * i / nx for i in range(nx + 1)]
    height = []
    for j in range(nz + 1):
        z, row = j / nz, []
        for u in xs:
            edge = max(0.0, 1 - abs(u) ** 6)
            r = ridge(u) * edge * (1 + (0 if abs(u) < .012 else rng.uniform(-.055, .035)))
            spur = (abs(((u * 9.5 + z * 1.2) % 2) - 1) - .5) * .20 + (abs(((u * 21 - z * 2.1) % 2) - 1) - .5) * .09
            h = r * (1 - z) ** 1.12 + spur * r * (z * (1 - z) * 4) ** .8 + rng.uniform(-.028, .028) * r * (0 if j == nz else 1)
            row.append(max(0.0, h) if j < nz else 0.0)
        height.append(row)
    peak = max(max(row) for row in height)
    nudge = [[(rng.uniform(-.32, .32) if 0 < i < nx and 0 < j < nz else 0) for i in range(nx + 1)] for j in range(nz + 1)]

    def point(i, j):
        return cx + (xs[i] + nudge[j][i] * 2 / nx) * half, base - height[j][i] / peak * (base - top)

    facets = {}
    sun = (-.74, .42, .52)
    for j in range(nz):
        for i in range(nx):
            for corners in (((i, j), (i + 1, j), (i, j + 1)), ((i + 1, j), (i + 1, j + 1), (i, j + 1))):
                a, b, c = ((xs[k] * 2.6, height[m][k] / peak * 1.5, m / nz * 1.7) for k, m in corners)
                u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
                normal = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
                if normal[1] < 0:
                    normal = tuple(-k for k in normal)
                length = sum(k * k for k in normal) ** .5 or 1
                light = max(0.0, min(1.0, (max(0.0, sum(p * q for p, q in zip(normal, sun)) / length) - .18) / .62))
                h = sum(height[m][k] for k, m in corners) / 3 / peak
                pts = [point(k, m) for k, m in corners]
                area = abs((pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[2][0] - pts[0][0]) * (pts[1][1] - pts[0][1])) / 2
                # bare rock in the shade below the snowline, but never as a splinter lost in the snow
                snow = h > .47 + .10 * (abs(((xs[i] * 13) % 2) - 1) - .5) and not (light < .12 and h < .60) or h > .40 and area < 90
                colour = _mix("#8179C4", "#FFE0CC", light) if snow else _mix("#37306C", "#B5627C", light)
                haze = max(0.0, 1 - h * 1.75) ** 1.25 * .78
                colour = tuple(p + (q - p) * haze for p, q in zip(colour, _mix("#E58C74", "#E58C74", 0)))
                if max(y for _, y in pts) - min(y for _, y in pts) + max(x for x, _ in pts) - min(x for x, _ in pts) >= 2:
                    facets.setdefault(_coarse(colour), []).append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in pts) + "Z")
    outline = "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in [point(i, 0) for i in range(nx + 1)]) + f"L{cx + half} {base}L{cx - half} {base}Z"
    # a hairline in each facet's own colour closes the seams between neighbours
    return (f'<path d="{outline}" fill="#6A4A82"/>'
            + "".join(f'<path d="{"".join(d)}" fill="{c}" stroke="{c}" stroke-width=".7" stroke-linejoin="round"/>' for c, d in facets.items()))
