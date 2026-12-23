"""A GitHub small enough to live in the tests: the GraphQL endpoint, and the few Git Data calls that save a file."""
import hashlib
import http.server
import json
import os
import re
import threading


def blob(text):
    data = text.encode()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class FakeGitHub:
    """`answers` is what GraphQL says, one after the other; `branches` maps a branch to its commit."""

    def __init__(self):
        self.answers, self.asked, self.tokens = [], [], []
        self.branches, self.commits, self.trees = {}, {}, {}
        self.calls, self.read_only, self.rule, self.before_update = [], False, None, None
        fake = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def handle_any(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "null")
                fake.tokens.append(self.headers.get("Authorization"))
                status, answer = fake.reply(self.command, self.path, body)
                data = json.dumps(answer).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_PATCH = handle_any

            def log_message(self, *_):
                pass

        os.environ["no_proxy"] = "127.0.0.1"
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": .01}, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    # a commit put there by somebody else
    def commit(self, branch, files, parents=()):
        tree = self.keep(self.trees, {path: blob(text) for path, text in files.items()})
        self.branches[branch] = self.keep(self.commits, {"tree": tree, "parents": list(parents)})
        return self.branches[branch]

    def files(self, branch):
        return self.trees[self.commits[self.branches[branch]]["tree"]]

    @staticmethod
    def keep(store, thing):
        sha = hashlib.sha1((json.dumps(thing, sort_keys=True) + str(len(store))).encode()).hexdigest()
        store[sha] = thing
        return sha

    def reply(self, method, path, body):
        if path == "/graphql":
            self.asked.append(body)
            return self.answers.pop(0)
        self.calls.append((method, path))
        what = re.sub(r"^/repos/octocat/octocat/git/", "", path)
        if method != "GET" and self.read_only:
            return 403, {"message": "Resource not accessible by integration"}
        if method == "GET" and what.startswith("ref/heads/"):
            sha = self.branches.get(what[len("ref/heads/"):])
            return (200, {"object": {"sha": sha}}) if sha else (404, {"message": "Not Found"})
        if method == "GET" and what.startswith("commits/"):
            c = self.commits[what[len("commits/"):]]
            return 200, {"tree": {"sha": c["tree"]}, "parents": [{"sha": p} for p in c["parents"]]}
        if method == "GET" and what.startswith("trees/"):
            return 200, {"tree": [{"path": p, "sha": s} for p, s in self.trees[what[len("trees/"):]].items()]}
        if (method, what) == ("POST", "trees"):
            files = dict(self.trees[body["base_tree"]]) if body.get("base_tree") else {}
            files.update({f["path"]: blob(f["content"]) for f in body["tree"]})
            return 201, {"sha": self.keep(self.trees, files)}
        if (method, what) == ("POST", "commits"):
            return 201, {"sha": self.keep(self.commits, {"tree": body["tree"], "parents": body["parents"], "message": body["message"]})}
        if (method, what) == ("POST", "refs"):
            branch = body["ref"][len("refs/heads/"):]
            if branch in self.branches:
                return 422, {"message": "Reference already exists"}
            self.branches[branch] = body["sha"]
            return 201, {}
        if method == "PATCH" and what.startswith("refs/heads/"):
            if self.rule:
                return 422, {"message": self.rule}
            if self.before_update:
                self.before_update, moved = None, self.before_update
                moved()
            branch = what[len("refs/heads/"):]
            if not body["force"] and self.branches[branch] not in self.commits[body["sha"]]["parents"]:
                return 422, {"message": "Update is not a fast forward"}
            self.branches[branch] = body["sha"]
            return 200, {}
        raise AssertionError(f"{method} {path}")
