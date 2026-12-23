"""Small helpers every part of the picture draws with."""


def num(v, digits=1):
    """A coordinate, as short as it can be written."""
    s = f"{v:.{digits}f}"
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return "0" if s in ("-0", "") else s


def rects(cells):
    """Many small rectangles (x, y, width, height) as one path."""
    return "".join(f"M{num(x)} {num(y)}h{num(w)}v{num(h)}h{num(-w)}z" for x, y, w, h in cells)


def gradient(name, y0, y1, stops):
    """A gradient from y0 down to y1."""
    return (f'<linearGradient id="{name}" x1="0" y1="{y0}" x2="0" y2="{y1}" gradientUnits="userSpaceOnUse">'
            + "".join(f'<stop offset="{at}" stop-color="{colour}"/>' for at, colour in stops) + "</linearGradient>")


def glow(name, colour, peak=1.0, core=None):
    """A light that eases to nothing, so no edge shows. It stands in for a blur, which every frame would pay for."""
    ease = ((0, 1), (.12, .72), (.25, .44), (.42, .2), (.62, .07), (.82, .015), (1, 0))
    return (f'<radialGradient id="{name}">'
            + "".join(f'<stop offset="{at}" stop-color="{core if core and not at else colour}" stop-opacity="{a * peak:.3f}"/>' for at, a in ease) + "</radialGradient>")
