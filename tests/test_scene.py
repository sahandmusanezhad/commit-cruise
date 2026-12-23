import dataclasses
import re
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

from cruise import car, letters, scene, year
from tests.test_year import answer

FULL = year.read(year.demo())
EMPTY = year.read(answer([0] * 368))
YEARS = {
    "a full year": FULL,
    "nothing yet": EMPTY,
    "one contribution, on the first day": year.read(answer([1] + [0] * 367)),
    "one contribution, today": year.read(answer([0] * 367 + [1])),
    "one huge week": year.read(answer([0, 1] * 90 + [4000] * 7 + [1, 0] * 90)),
    "busy every day": year.read(answer([999] * 368)),
    "a long name and big figures": dataclasses.replace(FULL, login="a" * 39, total=1234567, active=371, current=371, longest=371, pull_requests=98765,
                                                       stars=1234567, followers=234567, languages=(("Common Workflow Language", .4), ("Visual Basic .NET", .3), ("Objective-C++", .2))),
    "only the calendar": dataclasses.replace(FULL, pull_requests=None, stars=None, followers=None, languages=()),
    "a week-old calendar": year.read(answer([3, 0, 2])),
    "letters there are no outlines for": dataclasses.replace(FULL, login="zoë_✨", languages=(("Räkna", .6), ("Go", .4))),
}


def written(y, **options):
    """The picture, and every line of text in it as (words, left, right)."""
    lines, write = [], letters.Letters.write

    def spy(self, face, words, size, x, y, fill, middle=False):
        w = letters.width(face, words, size)
        lines.append((words, x - w / 2 if middle else x, x + w / 2 if middle else x + w))
        return write(self, face, words, size, x, y, fill, middle)
    with mock.patch.object(letters.Letters, "write", spy):
        return scene.draw(y, **options), lines


class Picture(unittest.TestCase):
    def test_a_readme_can_show_it(self):
        """No text to miss a font, no filter to repaint, no script, nothing from outside; every reference has its one target."""
        for name, y in YEARS.items():
            with self.subTest(name):
                svg = scene.draw(y)
                tags = {e.tag.split("}")[1] for e in ET.fromstring(svg).iter()}
                self.assertLessEqual(tags, {"svg", "title", "desc", "style", "defs", "clipPath", "linearGradient", "radialGradient", "stop", "g", "path", "rect", "circle", "ellipse", "use"})
                self.assertNotRegex(svg.replace('xmlns="http://www.w3.org/2000/svg"', ""), r"https?:|@import|data:|nan|inf\b")
                ids = re.findall(r'\bid="([^"]+)"', svg)
                self.assertEqual(len(ids), len(set(ids)))
                self.assertLessEqual(set(re.findall(r'(?:url\(|href=")#([^")]+)', svg)), set(ids))

    def test_nothing_waits_for_the_motion(self):
        """With motion off everything is there: things are hidden only inside keyframes."""
        svg = scene.draw(FULL)
        self.assertIn("@media (prefers-reduced-motion:reduce){*{animation:none!important}}", svg)
        style = re.search("<style>(.*)</style>", svg).group(1)
        still = re.sub(r"@keyframes \w+\{(?:[^{}]*\{[^{}]*\})*\}", "", style)
        self.assertNotIn("opacity", still)
        self.assertNotIn(' opacity="0"', svg)

    def test_words_stay_where_they_belong(self):
        for name, y in YEARS.items():
            svg, lines = written(y)
            end = float(re.search(r"@keyframes year\{to\{transform:translateX\(-([\d.]+)px\)", svg).group(1))
            for words, left, right in lines:
                with self.subTest(name, words=words):
                    self.assertGreaterEqual(left, 20)
                    moving = "year" in words or "week" in words or words in scene.MONTHS
                    self.assertLessEqual(right, end if moving else scene.W - 20)
            sign = next(line for line in lines if line[0].endswith("'s year"))
            self.assertLess(sign[2], scene.BEFORE)                          # the welcome stands before the first week

    def test_an_empty_year_is_open_country(self):
        svg, lines = written(EMPTY)
        words = [w for w, *_ in lines]
        self.assertIn("0", words)
        self.assertIn("contributions in the last 12 months", words)
        self.assertFalse([w for w in words if "Busiest" in w or "active" in w or "in a row" in w])
        self.assertIn("No contributions in the last 12 months", svg)

    def test_the_same_year_draws_the_same_picture(self):
        self.assertEqual(scene.draw(FULL), scene.draw(year.read(year.demo())))

    def test_a_login_cannot_write_markup(self):
        svg = scene.draw(dataclasses.replace(FULL, login='"><script>'))
        self.assertNotIn("<script", svg)
        ET.fromstring(svg)


    def test_no_star_among_the_words(self):
        svg, lines = written(FULL)
        words, left, right = lines[[w for w, *_ in lines].index("contributions in the last 12 months")]
        among = [x for x, y in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" fill-opacity', svg) if left < float(x) < right and 45 < float(y) < 75]
        self.assertEqual(among, [])


class Motion(unittest.TestCase):
    def test_every_lap_ends_where_it_began(self):
        svg = scene.draw(FULL)
        for name in ("year", "hills", "city"):
            with self.subTest(name):
                lap = re.search(rf"@keyframes {name}\{{to\{{transform:translateX\(-([\d.]+)px\)", svg).group(1)
                self.assertIn(f'x="{lap}"', svg)

    def test_the_wheels_do_not_slip(self):
        svg = scene.draw(FULL)
        lap = float(re.search(r"@keyframes year\{to\{transform:translateX\(-([\d.]+)px\)", svg).group(1))
        turn = float(re.search(r"--turn:([\d.]+)s", svg).group(1))
        self.assertAlmostEqual(turn * lap / scene.LAP, car.ROUND * scene.CAR, delta=1)

    def test_it_opens_with_the_busiest_week_ahead(self):
        svg = scene.draw(FULL)
        busiest = max(range(53), key=lambda i: FULL.weeks[i].total)
        opens = float(re.search(r"\.year\{transform:translateX\(-([\d.]+)px\)", svg).group(1))
        x = scene.BEFORE + busiest * scene.WEEK - opens
        self.assertTrue(scene.NOSE < x < scene.W - 200, x)


class Tower(unittest.TestCase):
    def test_a_busier_week_is_taller(self):
        heights = [scene.tower(year.Week("2026-12-20", (c,)), 100, 100).height for c in (1, 5, 20, 60, 100)]
        self.assertEqual(heights, sorted(set(heights)))

    def test_one_contribution_is_a_house(self):
        one = scene.tower(year.Week("2026-12-20", (1,)), 1, 1)
        self.assertLess(one.height, 90)
        self.assertLess(len(one.lit), one.rows)

    def test_a_column_of_windows_is_a_day(self):
        t = scene.tower(year.Week("2026-12-20", (0, 1, 0, 40, 100)), 141, 100)
        lit = [sum(1 for day, _ in t.lit if day == k) for k in range(7)]
        self.assertEqual([lit[0], lit[2], lit[5], lit[6]], [0, 0, 0, 0])
        self.assertTrue(1 <= lit[1] < lit[3] < lit[4])
        self.assertEqual(len(t.lit) + len(t.dark), 7 * t.rows)

    def test_it_looks_the_same_when_the_year_moves_on(self):
        week = year.Week("2026-06-07", (1, 2, 3, 4, 5, 6, 7))
        self.assertEqual(scene.tower(week, 100, 50), scene.tower(week, 100, 50))


class Facts(unittest.TestCase):
    def test_what_there_is_to_say(self):
        y = dataclasses.replace(FULL, active=157, current=5, longest=14, pull_requests=41, stars=1, followers=0, languages=(("Python", .6), ("Go", .4)))
        self.assertEqual(scene.facts(y), ["157 active days, 5 days in a row right now, 14 at best", "41 pull requests, 1 star", "Python 60%, Go 40%"])

    def test_runs(self):
        def first(**run):
            return scene.facts(dataclasses.replace(FULL, active=9, **run))[0]
        self.assertEqual(first(current=0, longest=4), "9 active days, 4 days in a row at best")
        self.assertEqual(first(current=4, longest=4), "9 active days, 4 days in a row right now, the best yet")
        self.assertEqual(first(current=1, longest=1), "9 active days")

    def test_hide(self):
        for name, gone in (("streak", "in a row"), ("pull-requests", "pull"), ("stars", "star"), ("followers", "follower"), ("languages", "%")):
            with self.subTest(name):
                self.assertIn(gone, " ".join(scene.facts(FULL)))
                self.assertNotIn(gone, " ".join(scene.facts(FULL, {name})))
        self.assertEqual(set(scene.FACTS), {"streak", "pull-requests", "stars", "followers", "languages"})

    def test_one_language_says_nothing(self):
        self.assertNotIn("%", " ".join(scene.facts(dataclasses.replace(FULL, languages=(("Go", 1.0),)))))


if __name__ == "__main__":
    unittest.main()
