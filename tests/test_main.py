import contextlib
import io
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cruise import __main__ as program
from cruise import car, github, scene, year

ROOT = Path(__file__).resolve().parents[1]


class Run(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.env = {"GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": "octocat/octocat", "GITHUB_ACTIONS": "true",
                    "GITHUB_OUTPUT": str(self.folder / "output"), "GITHUB_STEP_SUMMARY": str(self.folder / "summary")}
        self.saved = []
        for patch in (mock.patch.object(github, "ask", lambda login, token: year.demo(login)),
                      mock.patch.object(github, "save", lambda *a: self.saved.append(a) or True)):
            patch.start()
            self.addCleanup(patch.stop)

    def run_it(self, *args, **env):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {**self.env, **env}, clear=True), contextlib.redirect_stdout(out):
            return program.main(list(args)), out.getvalue()

    def test_the_job_saves_the_picture_and_says_what_to_paste(self):
        status, _ = self.run_it("--user=octocat", "--car=blue", "--hide=", "--branch=commit-cruise")
        self.assertEqual(status, 0)
        [(repository, branch, path, svg, token)] = self.saved
        self.assertEqual((repository, branch, path, token), ("octocat/octocat", "commit-cruise", "drive.svg", "t"))
        self.assertIn(car.COLOURS["blue"], svg)
        url = "https://raw.githubusercontent.com/octocat/octocat/commit-cruise/drive.svg"
        self.assertEqual((self.folder / "output").read_text(), f"url={url}\n")
        self.assertIn(f"[![A drive through octocat's year on GitHub]({url})](https://github.com/sahandmusanezhad/commit-cruise)", (self.folder / "summary").read_text())

    def test_the_options_as_people_write_them(self):
        self.run_it("--user= @octocat ", "--car=", "--hide=Pull requests, stars,\nfollowers", "--branch=x")
        words = re.search("<title[^>]*>(.*?)</title>", self.saved[0][3]).group(1)
        self.assertEqual(words, "octocat's year on GitHub")
        hidden = scene.draw(year.read(year.demo()), hide={"pull-requests", "stars", "followers"})
        self.assertEqual(self.saved[0][3], hidden)

    def test_a_wrong_option_says_what_is_right(self):
        for args, says in ((["--car=crimson"], "blue"), (["--hide=commits"], "languages"), (["--user="], "user")):
            with self.subTest(args):
                status, said = self.run_it("--user=octocat", "--branch=x", *args)
                self.assertEqual((status, self.saved), (1, []))
                self.assertRegex(said, f"^::error title=Commit Cruise::.*{says}")

    def test_trouble_with_github_ends_the_job_with_its_reason(self):
        def refuse(*_):
            raise github.Trouble("two\nlines, 100%")
        with mock.patch.object(github, "save", refuse):
            self.assertEqual(self.run_it("--user=octocat", "--branch=x"), (1, "::error title=Commit Cruise::two%0Alines, 100%25\n"))

    def test_without_a_token(self):
        status, said = self.run_it("--user=octocat", "--branch=x", GITHUB_TOKEN="")
        self.assertEqual(status, 1)
        self.assertIn("GITHUB_TOKEN", said)

    def test_a_preview_needs_nothing(self):
        out = self.folder / "deep" / "drive.svg"
        with mock.patch.object(github, "ask", side_effect=AssertionError):
            status, _ = self.run_it("--demo", f"--out={out}", GITHUB_TOKEN="", GITHUB_REPOSITORY="")
        self.assertEqual(status, 0)
        self.assertEqual(out.read_text(encoding="utf-8"), scene.draw(year.read(year.demo())))
        self.assertEqual(self.saved, [])


class Agree(unittest.TestCase):
    """The action, the program and the README talk about the same options."""
    action = (ROOT / "action.yml").read_text(encoding="utf-8")

    def test_every_input_reaches_the_program(self):
        inputs = re.findall(r"^  ([\w-]+):$", self.action.split("\ninputs:\n")[1].split("\noutputs:\n")[0], re.M)
        used = re.findall(r"\$\{\{ inputs\.([\w-]+) \}\}", self.action)
        self.assertEqual(sorted(inputs), sorted(used))
        passed = re.findall(r'--([\w-]+)="\$CRUISE_(\w+)"', self.action)
        self.assertEqual({a for a, _ in passed} | {"token"}, set(inputs))
        self.assertTrue(all(a.upper().replace("-", "_") == b for a, b in passed))
        self.assertNotIn("${{", self.action.split("run:")[1].split("env:")[0])          # an input must not become part of the script

    def test_the_marketplace_takes_it(self):
        self.assertLess(len(re.search("^description: (.*)$", self.action, re.M).group(1)), 125)
        self.assertRegex(self.action, r"(?m)^name: Commit Cruise$")
        self.assertRegex(self.action, r"(?m)^  color: (white|yellow|blue|green|orange|red|purple|gray-dark)$")


if __name__ == "__main__":
    unittest.main()
