import unittest
from unittest import mock

from cruise import github
from tests.fake_github import FakeGitHub, blob

USER = {"login": "octocat"}


class WithGitHub(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub()
        self.addCleanup(self.fake.close)
        for patch in (mock.patch.object(github, "API", self.fake.url), mock.patch.object(github, "GRAPHQL", self.fake.url + "/graphql"),
                      mock.patch("time.sleep")):
            patch.start()
            self.addCleanup(patch.stop)


class Ask(WithGitHub):
    def said(self, *errors):
        return 200, {"data": {"user": None}, "errors": list(errors)}

    def test_it_asks_about_the_user_with_the_token(self):
        self.fake.answers = [(200, {"data": {"user": USER}})]
        self.assertEqual(github.ask("octocat", "t0ken"), USER)
        self.assertEqual(self.fake.asked[0]["variables"], {"login": "octocat"})
        self.assertEqual(self.fake.tokens, ["Bearer t0ken"])

    def test_trouble_that_passes_is_waited_out(self):
        wrong = self.said({"message": "Something went wrong while executing your query."})
        self.fake.answers = [wrong, self.said({"type": "RATE_LIMITED", "message": "API rate limit exceeded"}), (502, {}), (200, {"data": {"user": USER}})]
        self.assertEqual(github.ask("octocat", "t"), USER)
        self.assertEqual({a["query"] for a in self.fake.asked}, {github.QUESTION})

    def test_when_the_whole_question_is_too_much_it_asks_the_short_one(self):
        self.fake.answers = [self.said({"type": "RESOURCE_LIMITS_EXCEEDED", "message": "too much"}), (200, {"data": {"user": USER}})]
        self.assertEqual(github.ask("octocat", "t"), USER)
        self.assertEqual([a["query"] for a in self.fake.asked], [github.QUESTION, github.SHORT])

    def test_a_question_that_keeps_timing_out_becomes_the_short_one(self):
        self.fake.answers = [(502, {})] * github.TRIES + [(200, {"data": {"user": USER}})]
        self.assertEqual(github.ask("octocat", "t"), USER)
        self.assertEqual(self.fake.asked[-1]["query"], github.SHORT)

    def test_nobody_by_that_name(self):
        self.fake.answers = [self.said({"type": "NOT_FOUND", "path": ["user"], "message": "Could not resolve to a User with the login of 'acme'."})]
        with self.assertRaisesRegex(github.Trouble, "acme.*organization"):
            github.ask("acme", "t")

    def test_a_token_github_does_not_know(self):
        self.fake.answers = [(401, {"message": "Bad credentials"})]
        with self.assertRaisesRegex(github.Trouble, "token"):
            github.ask("octocat", "t")

    def test_an_answer_without_a_user(self):
        self.fake.answers = [(200, {"data": {"user": None}})] * 2
        with self.assertRaises(github.Trouble):
            github.ask("octocat", "t")

    def test_it_gives_up_in_the_end(self):
        self.fake.answers = [(502, {})] * 2 * github.TRIES
        with self.assertRaisesRegex(github.Trouble, "octocat"):
            github.ask("octocat", "t")


class Save(WithGitHub):
    def save(self, text="<svg/>", branch="commit-cruise"):
        return github.save("octocat/octocat", branch, "drive.svg", text, "t")

    def head(self, branch="commit-cruise"):
        return self.fake.commits[self.fake.branches[branch]]

    def test_a_new_branch_holds_only_the_picture(self):
        self.assertTrue(self.save())
        self.assertEqual(self.fake.files("commit-cruise"), {"drive.svg": blob("<svg/>")})
        self.assertEqual(self.head()["parents"], [])

    def test_the_same_picture_is_not_saved_twice(self):
        self.save()
        self.fake.calls.clear()
        self.assertFalse(self.save())
        self.assertEqual({method for method, _ in self.fake.calls}, {"GET"})

    def test_new_pictures_do_not_pile_up(self):
        self.save("<svg>1</svg>")
        self.assertTrue(self.save("<svg>é2</svg>"))
        self.assertEqual(self.head()["parents"], [])
        self.assertEqual(self.fake.files("commit-cruise"), {"drive.svg": blob("<svg>é2</svg>")})

    def test_other_files_on_the_branch_stay(self):
        before = self.fake.commit("output", {"snake.svg": "s", "drive.svg": "old"})
        self.assertTrue(self.save(branch="output"))
        self.assertEqual(self.fake.files("output"), {"snake.svg": blob("s"), "drive.svg": blob("<svg/>")})
        self.assertEqual(self.head("output")["parents"], [before])

    def test_a_branch_with_a_past_keeps_it(self):
        first = self.fake.commit("output", {"notes.md": "n"})
        second = self.fake.commit("output", {"drive.svg": "old"}, parents=[first])
        self.save(branch="output")
        self.assertEqual(self.head("output")["parents"], [second])

    def test_a_branch_that_moves_meanwhile_is_read_again(self):
        self.fake.commit("output", {"snake.svg": "1"})
        self.fake.before_update = lambda: self.fake.commit("output", {"snake.svg": "2"})
        self.assertTrue(self.save(branch="output"))
        self.assertEqual(self.fake.files("output"), {"snake.svg": blob("2"), "drive.svg": blob("<svg/>")})

    def test_a_job_that_may_not_write_says_what_to_add(self):
        self.fake.read_only = True
        with self.assertRaisesRegex(github.Trouble, "contents: write"):
            self.save()

    def test_a_rule_that_locks_the_branch_is_passed_on(self):
        self.save("<svg>1</svg>")
        self.fake.rule = "Repository rule violations found"
        with self.assertRaisesRegex(github.Trouble, "commit-cruise.*rule violations"):
            self.save("<svg>2</svg>")

    def test_no_connection(self):
        with mock.patch.object(github, "API", "http://127.0.0.1:1"), self.assertRaisesRegex(github.Trouble, "could not be reached"):
            self.save()


if __name__ == "__main__":
    unittest.main()
