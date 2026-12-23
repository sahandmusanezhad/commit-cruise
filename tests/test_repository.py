"""What the README promises, and what the workflows run."""
import re
import unittest
from pathlib import Path

from cruise import __main__ as program
from cruise import car, scene

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
ACTION = (ROOT / "action.yml").read_text(encoding="utf-8")


class Readme(unittest.TestCase):
    def test_its_links_into_the_repository_lead_somewhere(self):
        links = [x for x in re.findall(r"\]\(([^)]+)\)", README) if not x.startswith("https://")]
        self.assertGreater(len(links), 5)
        headings = {"#" + re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", README, re.M)}
        for link in links:
            with self.subTest(link):
                self.assertTrue(link in headings if link.startswith("#") else (ROOT / link).exists())

    def test_the_table_has_every_option_and_every_choice(self):
        inputs = re.findall(r"^  ([\w-]+):$", ACTION.split("\ninputs:\n")[1].split("\noutputs:\n")[0], re.M)
        rows = dict(re.findall(r"^\| `([\w-]+)` \| (.+) \|$", README, re.M))
        self.assertEqual(sorted(rows), sorted(inputs))
        for option, choices in (("car", car.COLOURS), ("hide", scene.FACTS)):
            self.assertEqual([c for c in re.findall(r"`([^`]+)`", rows[option].split(" | ")[0]) if c[0] != '"'], list(choices))

    def test_the_job_to_copy(self):
        job = re.search(r"```yaml\n(name: .*?)```", README, re.S).group(1)
        self.assertIn("contents: write", job)
        self.assertIn("uses: sahandmusanezhad/commit-cruise@v1\n", job)
        self.assertIn(".github/workflows/commit-cruise.yml", job)

    def test_the_line_to_paste(self):
        line = re.search(r"```md\n(.*?)\n```", README, re.S).group(1)
        self.assertEqual(line, f"[![A drive through YOU's year on GitHub]({program.address('YOU/YOU', 'commit-cruise', 'https://github.com')})]({program.HOME})")


class Workflows(unittest.TestCase):
    def test_what_they_use_is_pinned(self):
        """A tag can be moved and a commit cannot, so every action is pinned to one, with its release named beside it."""
        for file in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
            for use in re.findall(r"uses: (.+)", file.read_text(encoding="utf-8")):
                with self.subTest(file.name, use=use):
                    self.assertRegex(use, r"^(\./|[\w./-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+)$")


if __name__ == "__main__":
    unittest.main()
