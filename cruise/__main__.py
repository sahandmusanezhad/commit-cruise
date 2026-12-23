"""Draw somebody's last year on GitHub, and save the picture.

    python3 -m cruise --demo --out drive.svg                                     a made-up year, without asking GitHub
    GITHUB_TOKEN=... python3 -m cruise --user octocat --out drive.svg            a real one
    GITHUB_TOKEN=... python3 -m cruise --user octocat --branch commit-cruise     what the action does
"""
import argparse
import os
import re
import sys
import urllib.parse
from pathlib import Path

from . import car, github, scene, year

HOME = "https://github.com/sahandmusanezhad/commit-cruise"
PICTURE = "drive.svg"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m cruise", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--user", default="", help="whose year to draw")
    parser.add_argument("--car", default="", help=f"{', '.join(car.COLOURS)}, or a code like #3FB950 (red)")
    parser.add_argument("--hide", default="", help=f"what to leave out, with commas between: {', '.join(scene.FACTS)}")
    parser.add_argument("--out", type=Path, help="write the picture to this file")
    parser.add_argument("--branch", default="", help=f"save it as {PICTURE} on this branch of $GITHUB_REPOSITORY")
    parser.add_argument("--demo", action="store_true", help="draw a made-up year, without asking GitHub")
    options = parser.parse_args(argv)
    if not options.out and not options.branch:
        parser.error("say where the picture goes: --out or --branch")
    try:
        run(options, os.environ)
    except (github.Trouble, ValueError) as e:
        if os.environ.get("GITHUB_ACTIONS"):                    # one line, in the form that Actions shows at the top of the run
            print("::error title=Commit Cruise::" + str(e).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"))
        else:
            print(e, file=sys.stderr)
        return 1
    return 0


def run(options, env):
    colour, hide, login = car.paint(options.car), hidden(options.hide), options.user.strip().lstrip("@")
    token = env.get("GITHUB_TOKEN")
    if options.demo:
        answer = year.demo(login or "octocat")
    elif not login:
        raise ValueError("whose year? `user` is empty")
    elif not token:
        raise ValueError("there is no token to ask GitHub with: set GITHUB_TOKEN")
    else:
        answer = github.ask(login, token)
    the_year = year.read(answer)
    svg = scene.draw(the_year, colour, hide)
    if options.out:
        options.out.parent.mkdir(parents=True, exist_ok=True)
        options.out.write_text(svg, encoding="utf-8")
        print(f"Wrote {options.out} ({len(svg):,} characters)")
    if options.branch:
        repository = env.get("GITHUB_REPOSITORY")
        if not repository or not token:
            raise ValueError("a branch needs GITHUB_REPOSITORY and GITHUB_TOKEN")
        new = github.save(repository, options.branch, PICTURE, svg, token)
        url = address(repository, options.branch, env.get("GITHUB_SERVER_URL") or "https://github.com")
        print(f"{the_year.login}: {the_year.total:,} contributions. {'Saved' if new else 'Nothing changed at'} {url}")
        report(env, url, the_year.login)


def hidden(value):
    """The facts to leave out, from a list as people write it: "Pull requests, stars"."""
    names = {re.sub(r"[\s_]+", "-", part.strip().lower()) for part in re.split(r"[,\n]", value)} - {""}
    unknown = sorted(names - set(scene.FACTS))
    if unknown:
        raise ValueError(f"cannot hide {', '.join(unknown)}: `hide` takes {', '.join(scene.FACTS)}")
    return names


def address(repository, branch, server):
    branch = urllib.parse.quote(branch)
    if server == "https://github.com":
        return f"https://raw.githubusercontent.com/{repository}/{branch}/{PICTURE}"
    return f"{server}/{repository}/raw/{branch}/{PICTURE}"


def report(env, url, login):
    """Hand the address to the steps after this one, and the line for the README to whoever reads the run."""
    line = f"[![A drive through {login}'s year on GitHub]({url})]({HOME})"
    for name, words in (("GITHUB_OUTPUT", f"url={url}\n"),
                        ("GITHUB_STEP_SUMMARY", f"### The year of {login} is on the road\n\n{line}\n\nPaste this line into your README once. This job keeps the picture in it up to date.\n\n```md\n{line}\n```\n")):
        if env.get(name):
            with open(env[name], "a", encoding="utf-8") as f:
                f.write(words)


if __name__ == "__main__":
    sys.exit(main())
