"""The two things this needs GitHub for: asking about a year, and saving the picture on a branch."""
import hashlib
import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("GITHUB_API_URL") or "https://api.github.com"
GRAPHQL = os.environ.get("GITHUB_GRAPHQL_URL") or "https://api.github.com/graphql"
TRIES, WAIT = 4, 3                  # how often to ask, and the first wait in seconds; each wait after it is twice as long

CALENDAR = "contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }"
QUESTION = """
query($login: String!) {
  user(login: $login) {
    login
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: STARGAZERS, direction: DESC}) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection { totalPullRequestContributions restrictedContributionsCount %s }
  }
}""" % CALENDAR
SHORT = "query($login: String!) { user(login: $login) { login contributionsCollection { %s } } }" % CALENDAR


class Trouble(Exception):
    """Something the owner of the job has to know, in words for its log."""


def _send(method, url, token, body=None):
    """The status and the answer of one request, asked again while the trouble is GitHub's own and may pass."""
    for left in reversed(range(TRIES)):
        request = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(), headers={
            "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "Content-Type": "application/json", "User-Agent": "commit-cruise"})
        try:
            with urllib.request.urlopen(request, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            answer = _answer(e)
            limited = e.code == 429 or e.code == 403 and "rate limit" in answer["message"].lower()
            if not left or not (limited or e.code >= 500):
                return e.code, answer
        except (OSError, ValueError, http.client.HTTPException) as e:      # no connection, or an answer cut short
            if not left:
                raise Trouble(f"GitHub could not be reached: {e}") from e
        _wait(left)


def _answer(error):
    try:
        answer = json.loads(error.read())
    except (OSError, ValueError, http.client.HTTPException):
        answer = None
    answer = answer if isinstance(answer, dict) else {}
    return {**answer, "message": str(answer.get("message") or error.reason)}


def _wait(left):
    time.sleep(WAIT * 2 ** (TRIES - 1 - left))


def ask(login, token):
    """What GitHub says about a user and their last year. When the whole question is too much for it, the short one."""
    said = ""
    for question in (QUESTION, SHORT):
        for left in reversed(range(TRIES)):
            status, answer = _send("POST", GRAPHQL, token, {"query": question, "variables": {"login": login}})
            if status == 401:
                raise Trouble("GitHub does not accept the token. Leave `token` out to use the job's own.")
            errors = answer.get("errors") or []
            if any(e.get("type") == "NOT_FOUND" and e.get("path") == ["user"] for e in errors):
                raise Trouble(f"There is no GitHub user called {login}. If that is an organization, set `user` to the login of a person.")
            user = (answer.get("data") or {}).get("user")
            if user and not errors:
                return user
            said = "; ".join(str(e.get("message")) for e in errors) or f"{status} {answer.get('message', '')}"
            # GitHub's own trouble comes with a 200 too, so only its words tell it from a question it will not answer
            passing = any(e.get("type") in ("RATE_LIMITED", "RATE_LIMIT") or str(e.get("message")).startswith("Something went wrong") for e in errors)
            if not passing or not left:
                break
            _wait(left)
    raise Trouble(f"GitHub did not say anything about {login}: {said}")


def save(repository, branch, path, text, token):
    """Put a file on a branch. False if the branch already has it just like that.

    A branch with nothing else on it is kept at a single commit, so a new picture every day does not make the repository
    grow. On any other branch the file is one more commit, and everything already there stays.
    """
    def git(method, what, body=None, expect=()):
        status, answer = _send(method, f"{API}/repos/{repository}/git/{urllib.parse.quote(what)}", token, body)
        if status < 300 or status in expect:
            return status, answer
        if method != "GET" and status in (401, 403, 404):
            raise Trouble(f"This job may not write to {repository} ({answer['message']}). Its workflow needs these two lines: "
                          "`permissions:` and, indented under it, `contents: write`.")
        raise Trouble(f"GitHub refused {method} {what} in {repository}: {status} {answer['message']}")

    data = text.encode()
    same = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    for _ in range(TRIES):          # somebody else may move the branch while this is at work
        there, answer = git("GET", f"ref/heads/{branch}", expect=(404,))
        tree, parents, alone = {}, [], True
        if there == 200:
            head = answer["object"]["sha"]
            commit = git("GET", f"commits/{head}")[1]
            files = {f["path"]: f["sha"] for f in git("GET", f"trees/{commit['tree']['sha']}")[1]["tree"]}
            if files.get(path) == same:
                return False
            alone = set(files) == {path} and not commit["parents"]
            if not alone:
                tree, parents = {"base_tree": commit["tree"]["sha"]}, [head]
        tree = git("POST", "trees", {**tree, "tree": [{"path": path, "mode": "100644", "type": "blob", "content": text}]})[1]["sha"]
        new = git("POST", "commits", {"message": "Draw the last year", "tree": tree, "parents": parents})[1]["sha"]
        if there == 200:
            status, answer = git("PATCH", f"refs/heads/{branch}", {"sha": new, "force": alone}, expect=(409, 422))
        else:
            status, answer = git("POST", "refs", {"ref": f"refs/heads/{branch}", "sha": new}, expect=(409, 422))
        if status < 300:
            return True
    raise Trouble(f"GitHub did not move the branch {branch} of {repository}: {answer['message']}")
