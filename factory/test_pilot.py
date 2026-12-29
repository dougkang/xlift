import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pilot


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.issue = dict(number=35, title="align bars", body="issue text", updated_at="1",
                          state="open", labels=[{"name": pilot.LABEL}])
        self.event = dict(repository={"full_name": pilot.REPO}, sender={"login": "dougkang"},
                          issue=self.issue, action="labeled", label={"name": pilot.LABEL})
        self.job = pilot.prepare(self.event, "abc")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_rejects_other_senders_and_labels(self):
        for change in [dict(sender={"login": "other"}), dict(label={"name": "bug"}),
                       dict(action="unlabeled"), dict(repository={"full_name": "fork/xlift"})]:
            with self.assertRaises(ValueError):
                pilot.prepare({**self.event, **change}, "abc")

    def test_same_event_claimed_once(self):
        with patch.object(pilot, "ROOT", self.root), patch.object(pilot, "current"):
            pilot.claim(self.job)
            with self.assertRaises(FileExistsError):
                pilot.claim(pilot.prepare(self.event, "abc"))

    def check_live(self, issue, user="dougkang"):
        history = [dict(event="labeled", label={"name": pilot.LABEL}, actor={"login": user})]
        replies = [io.BytesIO(json.dumps(v).encode()) for v in [{"sha": "abc"}, issue, history]]
        with patch.object(pilot, "git", return_value="abc"), \
             patch("urllib.request.urlopen", side_effect=replies):
            pilot.current(self.job)

    def test_live_approval(self):
        self.check_live(self.issue)
        with self.assertRaises(ValueError):
            self.check_live(self.issue, "other")

    def test_stale_or_cancelled(self):
        for change in [dict(state="closed"), dict(labels=[]), dict(body="new scope"),
                       dict(updated_at="2")]:
            with self.assertRaises(ValueError):
                self.check_live({**self.issue, **change})

    def test_scope(self):
        pilot.run("git", "init", "-q", cwd=self.root)
        test = self.root / "frontend/tests/sample.test.ts"
        test.parent.mkdir(parents=True)
        test.write_text("test()\n")
        self.assertIn(b"sample.test.ts", pilot.candidate(self.root))
        (self.root / "outside").write_text("unexpected")
        with self.assertRaises(ValueError):
            pilot.candidate(self.root)
