import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import worker as w
from pilot import brief, LABEL


class FakeGitHub(w.GitHub):
    def __init__(self):
        self.issue = dict(number=35, title="Align player bars", body="long names", updated_at="t",
                          state="open", labels=[dict(name=LABEL)])
        self.base = "a" * 40
        self.job = brief(self.issue, self.base)
        self.ref = None
        self.prs = []
        self.posts = []
        self.actor = "dougkang"

    def request(self, path, data=None, archive=False):
        if data:
            self.posts.append((path, data))
            if path in ("git/trees", "git/commits"):
                return {"sha": "b" * 40}
            if path == "git/refs":
                self.ref = {"object": {"sha": data["sha"]}}
                return self.ref
            if path == "pulls":
                self.prs.append({"html_url": "draft/36"})
                return self.prs[-1]
        if path.startswith("actions/workflows/"):
            return {"workflow_runs": [{"id": 9, "head_sha": self.base, "actor": {"login": "dougkang"},
                                       "head_branch": "main", "head_repository": {"full_name": w.REPO}}]}
        if path == "actions/runs/9/artifacts":
            return {"artifacts": [{"expired": False, "name": "factory-35", "id": 17}]}
        if archive and path == "actions/artifacts/17/zip":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("job.json", json.dumps(self.job))
            return buf.getvalue()
        if path == "issues/35":
            return self.issue
        if path.startswith("issues/35/events"):
            return [{"event": "labeled", "actor": {"login": self.actor}, "label": {"name": LABEL}}]
        if path == "commits/main":
            return {"sha": self.base, "commit": {"tree": {"sha": "tree"}}}
        if path.startswith("pulls?"):
            return self.prs
        if path.startswith("git/ref/"):
            return self.ref
        if path.startswith("git/commits/"):
            return {"message": self.posts[1][1]["message"], "parents": [{"sha": self.base}]}
        raise AssertionError(path)


def fix(root, job):
    return [{"path": "frontend/src/chart.ts", "content": "export const step = 18;"},
            {"path": "frontend/tests/chart.test.ts", "content": "it('aligns', () => {});"}]


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeGitHub()
        self.job = self.api.job
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name).resolve()
        for mock in [patch("worker.subprocess.run"), patch("worker.git", return_value=self.api.base)]:
            mock.start()
            self.addCleanup(mock.stop)

    def test_artifact_to_one_draft_after_restart(self):
        process = w.process
        with patch("worker.process", side_effect=lambda api, job: process(api, job, fix)):
            w.tick(self.api, self.path)
            w.tick(self.api, self.path)
        self.assertEqual([p for p, _ in self.api.posts], ["git/trees", "git/commits", "git/refs", "pulls"])
        payload = self.api.posts[-1][1]
        self.assertTrue(payload["draft"])
        self.assertEqual(payload["base"], "main")
        self.assertTrue(payload["head"].startswith("factory/issue-35-"))
        self.assertEqual(json.loads((self.path / "jobs.json").read_text())["9"]["result"], "draft/36")

    def test_cancelled_during_generation(self):
        def cancelled(root, job):
            self.api.issue["labels"] = []
            return fix(root, job)
        with self.assertRaises(w.Blocked):
            w.process(self.api, self.job, cancelled)
        self.assertFalse(self.api.posts)

    def test_wrong_actor_and_new_main(self):
        self.api.actor = "someone-else"
        with self.assertRaises(w.Blocked):
            w.process(self.api, self.job, fix)
        self.api.actor = "dougkang"
        self.api.base = "different"
        with self.assertRaises(w.Blocked):
            w.process(self.api, self.job, fix)

    def test_retry_after_branch_created(self):
        send = self.api.request
        def interrupted(path, *args, **kwargs):
            if path == "pulls":
                raise TimeoutError
            return send(path, *args, **kwargs)
        with patch.object(self.api, "request", side_effect=interrupted), self.assertRaises(TimeoutError):
            w.process(self.api, self.job, fix)
        self.assertEqual(w.process(self.api, self.job, self.fail), "draft/36")
        self.assertEqual(w.process(self.api, self.job, self.fail), "draft/36")
        self.assertEqual(len(self.api.posts), 4)

    def test_deny_untrusted_paths_and_test_edits(self):
        test = self.path / "frontend/tests/old.test.ts"
        test.parent.mkdir(parents=True)
        test.touch()
        for p in ["frontend/tests/old.test.ts", "frontend/src/../bad.ts", ".github/workflows/a.yml",
                  "frontend/src/api/client.ts", "frontend/tests/setup.ts", "/tmp/test.ts"]:
            with self.subTest(path=p), self.assertRaises(w.Blocked):
                w.validate(self.path, fix(None, None) + [dict(path=p, content="x")])

    def test_retry_budget(self):
        with patch("worker.process", side_effect=TimeoutError) as mock:
            for _ in range(2):
                with self.assertRaises(TimeoutError):
                    w.tick(self.api, self.path)
            w.tick(self.api, self.path)
            self.assertEqual(mock.call_count, 2)
