"""A year of contributions in numbers: GitHub's answer goes in, what the picture shows comes out."""
import datetime as dt
import random
from dataclasses import dataclass
from typing import Optional, Tuple

WEEKS = 53
# Most of the bytes GitHub counts under these are generated or copied in, so they say little about what somebody writes.
NOT_WRITTEN = {"Jupyter Notebook", "HTML", "CSS"}


@dataclass(frozen=True)
class Week:
    start: str                      # its Sunday, "2026-12-20"
    days: Tuple[int, ...]           # the contributions of each day from then on; the last week is still going

    @property
    def total(self):
        return sum(self.days)


@dataclass(frozen=True)
class Year:
    login: str
    total: int
    weeks: Tuple[Week, ...]
    active: int                     # days with a contribution
    current: int                    # days in a row up to now
    longest: int                    # days in a row at best
    pull_requests: Optional[int]    # None is "not known", which the picture leaves out
    stars: Optional[int]
    followers: Optional[int]
    languages: Tuple[Tuple[str, float], ...]


def read(user):
    """The Year in GitHub's answer for a user (see github.QUESTION)."""
    made = user["contributionsCollection"]
    calendar = made["contributionCalendar"]
    weeks = tuple(_week(w["contributionDays"]) for w in calendar["weeks"] if w["contributionDays"])
    days = [c for w in weeks for c in w.days]
    repositories = user.get("repositories")
    # The calendar can count private work, but the job's token cannot see private pull requests. While some of the year
    # is hidden from it, their number would be a part passed off as the whole.
    pulls = None if made.get("restrictedContributionsCount") else made.get("totalPullRequestContributions")
    return Year(
        login=user["login"], total=calendar["totalContributions"], weeks=weeks[-WEEKS:],
        active=sum(1 for c in days if c), current=_current(days), longest=_longest(days), pull_requests=pulls,
        stars=sum(r["stargazerCount"] for r in repositories["nodes"]) if repositories else None,
        followers=(user.get("followers") or {}).get("totalCount"),
        languages=_languages(repositories["nodes"]) if repositories else ())


def _week(days):
    first = dt.date.fromisoformat(days[0]["date"])
    before = first.isoweekday() % 7                     # a calendar can begin in the middle of a week
    return Week((first - dt.timedelta(days=before)).isoformat(), (0,) * before + tuple(d["contributionCount"] for d in days))


def _current(days):
    if days and not days[-1]:       # today is not over yet
        days = days[:-1]
    run = 0
    for c in reversed(days):
        if not c:
            break
        run += 1
    return run


def _longest(days):
    best = run = 0
    for c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    return best


def _languages(repositories):
    """The three languages with the most code, and each one's share of all of it."""
    sizes = {}
    for r in repositories:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            if name not in NOT_WRITTEN:
                sizes[name] = sizes.get(name, 0) + e["size"]
    whole = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return tuple((name, size / whole) for name, size in top if size / whole >= .01)


# Two made-up years, as how busy each week was. One had a slow winter, a push in spring, weeks off and a big autumn.
BUSY = (1, 2, 0, 2, 3, 5, 4, 6, 9, 7, 4, 2, 0, 0, 3, 6, 8, 11, 14, 10, 8, 5, 6, 3, 1, 0,
        0, 0, 2, 0, 0, 4, 7, 9, 6, 10, 13, 17, 12, 9, 14, 19, 24, 16, 12, 15, 21, 13, 10, 7, 11, 8, 6)
# The other had a week here and there.
QUIET = (0, 0, 1, 0, 0, 0, 1, 2, 0, 0, 0, 1, 0, 0, 0, 0, 2, 3, 1, 0, 0, 0, 0, 1, 0, 0,
         0, 0, 0, 0, 1, 1, 0, 0, 2, 0, 0, 0, 1, 3, 5, 2, 0, 0, 1, 0, 2, 0, 0, 1, 0, 0, 1)


def demo(login="octocat", moods=BUSY, seed=34, pulls=127, stars=214, followers=86, **code):
    """A made-up answer, for trying the drawing out without asking GitHub. It is the same every time."""
    rng, day, weeks = random.Random(seed), dt.date(2025, 12, 21), []
    for mood in moods:
        days = []
        for weekday in range(7):
            rests = rng.random() < (.55 if weekday in (0, 6) else .12 if mood > 3 else .5)
            days.append({"date": day.isoformat(), "contributionCount": 0 if rests or not mood else round(mood * rng.uniform(.4, 1.7))})
            day += dt.timedelta(days=1)
        weeks.append({"contributionDays": days})
    total = sum(d["contributionCount"] for w in weeks for d in w["contributionDays"])
    sizes = code or {"Python": 620, "TypeScript": 250, "Go": 130}
    return {"login": login, "followers": {"totalCount": followers},
            "repositories": {"nodes": [{"stargazerCount": stars, "languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in sizes.items()]}}]},
            "contributionsCollection": {"totalPullRequestContributions": pulls, "restrictedContributionsCount": 0,
                                        "contributionCalendar": {"totalContributions": total, "weeks": weeks}}}
