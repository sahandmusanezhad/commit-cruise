#!/usr/bin/env python3
"""Draw the pictures in this folder, or with --check make sure that they are what the code draws."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cruise import car, night, scene, year                          # noqa: E402  (after the path is set)
from cruise.draw import gradient                                    # noqa: E402
from cruise.letters import LABEL, Letters                           # noqa: E402


def own(svg, name):
    """The same drawing with ids of its own, so that several cars fit in one picture."""
    return re.sub(r'(\bid="|url\(#|href="#)', rf"\g<1>{name}-", svg)


def colours():
    """Every car there is, three to a road."""
    text, cell, row, cars, defs = Letters(), 1280 / 3, 196, [], []
    for i, (name, colour) in enumerate(car.COLOURS.items()):
        x, y = i % 3 * cell, i // 3 * row
        if i % 3 == 0:
            cars.append(f'<g transform="translate(0 {y})"><rect width="1280" height="104" fill="url(#dusk)"/><rect y="104" width="1280" height="{row - 104}" fill="#171A3A"/>'
                        '<path d="M0 104H1280" stroke="#FF9A6B" stroke-opacity=".5" stroke-width="2.4"/></g>')
        defs.append(own(car.defs(colour), name))
        cars.append(f'<g transform="translate({x + 44:.1f} {y + 48}) scale(.36)">{own(car.car(colour), name)}</g>' + text.write(LABEL, name, 28, x + cell / 2 - 8, y + 174, night.PALE, middle=True))
    h = row * 3
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="{h}" viewBox="0 0 1280 {h}" fill="none" role="img" aria-labelledby="title">'
            f'<title id="title">The car in {", ".join(car.COLOURS)}</title><style>:root{{--turn:1.4s}}{car.CSS}{scene.STILL}</style>'
            f'<defs><clipPath id="frame"><rect width="1280" height="{h}" rx="18"/></clipPath>{gradient("dusk", 0, 104, ((0, "#3A2F6E"), (.45, "#8D4271"), (.8, "#E06A55"), (1, "#FFAE66")))}'
            f'{text.defs()}{"".join(defs)}</defs><g clip-path="url(#frame)">{"".join(cars)}</g></svg>\n')


def pictures():
    quiet = year.demo("hubot", moods=year.QUIET, seed=13, pulls=9, stars=4, followers=11, JavaScript=700, Shell=300)
    return {"busy.svg": scene.draw(year.read(year.demo())), "quiet.svg": scene.draw(year.read(quiet), car.COLOURS["blue"]), "colours.svg": colours()}


if __name__ == "__main__":
    stale = []
    for name, svg in pictures().items():
        file = HERE / name
        if "--check" in sys.argv:
            if not file.exists() or file.read_text(encoding="utf-8") != svg:
                stale.append(name)
        else:
            file.write_text(svg, encoding="utf-8")
            print(f"examples/{name}: {len(svg):,} characters")
    if stale:
        sys.exit(f"not what the code draws: {', '.join(stale)}. Run python3 examples/draw.py and commit the result.")
