import datetime as dt
import unittest

from cruise import year


def answer(counts, end="2026-12-23", **more):
    """GitHub's answer for a user whose last days had these contributions, in weeks that start on Sunday."""
    last = dt.date.fromisoformat(end)
    days = [(last - dt.timedelta(days=len(counts) - 1 - i), c) for i, c in enumerate(counts)]
    weeks = []
    for day, c in days:
        if not weeks or day.weekday() == 6:
            weeks.append({"contributionDays": []})
        weeks[-1]["contributionDays"].append({"date": day.isoformat(), "contributionCount": c})
    made = {"totalPullRequestContributions": 7, "restrictedContributionsCount": 0,
            "contributionCalendar": {"totalContributions": sum(counts), "weeks": weeks}}
    made.update(more.pop("made", {}))
    return {"login": "octocat", "followers": {"totalCount": 12}, "repositories": {"nodes": []}, "contributionsCollection": made, **more}


def repo(stars=0, **sizes):
    return {"stargazerCount": stars, "languages": {"edges": [{"size": s, "node": {"name": n.replace("_", " ")}} for n, s in sizes.items()]}}


class Read(unittest.TestCase):
    def test_totals_and_weeks(self):
        y = year.read(answer([1, 0, 2, 0, 0, 3, 4, 5, 0, 6]))
        self.assertEqual((y.login, y.total, y.active), ("octocat", 21, 6))
        self.assertEqual([w.total for w in y.weeks], [6, 15])       # 14 to 19 December, then 20 to 23
        self.assertEqual(y.weeks[1].start, "2026-12-20")
        self.assertEqual(y.weeks[1].days, (4, 5, 0, 6))

    def test_a_calendar_that_begins_in_the_middle_of_a_week(self):
        """Every week starts on its Sunday, so that a column of windows is the same day of the week all along the road."""
        first = year.read(answer([5, 6, 7, 1], end="2026-12-20")).weeks[0]         # Thursday, Friday, Saturday, and a new week
        self.assertEqual(first, year.Week("2026-12-13", (0, 0, 0, 0, 5, 6, 7)))

    def test_today_is_not_over_yet(self):
        self.assertEqual(year.read(answer([0, 1, 1, 1, 0])).current, 3)
        self.assertEqual(year.read(answer([0, 1, 1, 0, 0])).current, 0)
        self.assertEqual(year.read(answer([0, 1, 1, 1, 1])).current, 4)

    def test_longest_run(self):
        self.assertEqual(year.read(answer([1, 1, 1, 0, 1, 1, 0, 0])).longest, 3)
        self.assertEqual(year.read(answer([0] * 20)).longest, 0)

    def test_a_calendar_of_54_weeks_keeps_the_last_53(self):
        y = year.read(answer([1] * (7 * 53 + 4)))
        self.assertEqual(len(y.weeks), 53)
        self.assertEqual(y.weeks[-1].start, "2026-12-20")

    def test_pull_requests_are_left_out_when_some_of_the_year_is_private(self):
        self.assertEqual(year.read(answer([1])).pull_requests, 7)
        self.assertIsNone(year.read(answer([1], made={"restrictedContributionsCount": 3})).pull_requests)

    def test_stars_and_languages(self):
        y = year.read(answer([1], repositories={"nodes": [repo(3, Python=600, Shell=5, HTML=9000), repo(4, Python=100, Go=300, Jupyter_Notebook=9999)]}))
        self.assertEqual(y.stars, 7)
        self.assertEqual([(n, round(s, 2)) for n, s in y.languages], [("Python", .7), ("Go", .3)])       # Shell is under 1%

    def test_the_short_answer_has_only_contributions(self):
        a = answer([1, 2])
        short = {"login": "octocat", "contributionsCollection": {"contributionCalendar": a["contributionsCollection"]["contributionCalendar"]}}
        y = year.read(short)
        self.assertEqual((y.total, y.pull_requests, y.stars, y.followers, y.languages), (3, None, None, None, ()))

    def test_an_empty_calendar(self):
        y = year.read({"login": "ghost", "contributionsCollection": {"contributionCalendar": {"totalContributions": 0, "weeks": []}}})
        self.assertEqual((y.total, y.weeks, y.current, y.longest, y.active), (0, (), 0, 0, 0))


class Demo(unittest.TestCase):
    def test_it_is_a_full_year_and_the_same_every_time(self):
        y = year.read(year.demo())
        self.assertEqual(y, year.read(year.demo()))
        self.assertEqual(len(y.weeks), 53)
        self.assertEqual(y.total, sum(w.total for w in y.weeks))
        self.assertTrue(any(w.total == 0 for w in y.weeks))          # it shows open country too


if __name__ == "__main__":
    unittest.main()
