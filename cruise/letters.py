"""Words as outlines. A picture in a README cannot load a font, so every letter is a shape, defined once and placed with <use>.

glyphs.json holds, for each of the two faces, a letter's advance and its outline at 100 units to the em. They come from
Big Shoulders (the headline's figures) and Barlow Condensed (the rest), both under the SIL Open Font License: see licenses/.
"""
import json
import unicodedata
from pathlib import Path

from .draw import num

GLYPHS = json.loads(Path(__file__).with_name("glyphs.json").read_text(encoding="utf-8"))
HEADLINE, LABEL = "headline", "label"


def plain(words):
    """The words in the letters there are: accents come off, and what is left over becomes a question mark."""
    bare = (ch for ch in unicodedata.normalize("NFKD", words) if not unicodedata.combining(ch))
    return "".join(ch if ch in GLYPHS[LABEL] else "?" for ch in bare)


def width(face, words, size):
    return sum(GLYPHS[face][ch][0] for ch in words) * size / 100


def fit(face, words, size, room):
    """The size asked for, or the largest one at which the words fit the room."""
    return min(size, size * room / max(width(face, words, size), 1))


class Letters:
    """Writes lines of text, and remembers which letters the picture has to define."""

    def __init__(self):
        self.used = set()

    def write(self, face, words, size, x, y, fill, middle=False):
        parts, at = [], 0.0
        for ch in words:
            advance, outline = GLYPHS[face][ch]
            if outline:
                self.used.add((face, ch))
                parts.append(f'<use href="#{face[0]}{ord(ch):x}" x="{num(at)}"/>')
            at += advance
        x -= at * size / 200 if middle else 0
        return f'<g transform="translate({num(x)} {num(y)}) scale({num(size / 100, 4)})" fill="{fill}">{"".join(parts)}</g>'

    def defs(self):
        return "".join(f'<path id="{face[0]}{ord(ch):x}" d="{GLYPHS[face][ch][1]}"/>' for face, ch in sorted(self.used))
