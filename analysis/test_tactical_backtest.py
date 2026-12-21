"""Run with backend/.venv/bin/python -m unittest discover -s analysis -p test_tactical_backtest.py."""

import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np

import tactical_backtest as bt
import tactical_metrics as metrics

HEADER = "week,team_id,opponent_id,fgm,fga,ftm,fta,tpm,pts,reb,ast,stl,blk,to,cat_wins,captured_at,week_start,week_end"
STAMP = "2026-11-01T22:00:00-08:00,2026-10-26,2026-11-01"
FINAL = f"""2,a,b,2,4,3,4,1,8,9,8,7,6,5,8,{STAMP}
2,b,a,1,4,1,4,0,3,8,7,6,5,4,1,{STAMP}"""


class TestReplay(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.final = self.root / "archive/2026-27/week-02/entry-001/raw-matchups.csv"
        self.final.parent.mkdir(parents=True)
        self.final.write_text(HEADER + "\n" + FINAL)
        self.daily = self.root / "data/matchups"
        self.daily.mkdir(parents=True)
        (self.root / "data/rosters").mkdir()

    def test_excludes_final_day_and_never_uses_final_totals_for_opening(self):
        (self.root / "data/rosters/2026-10-25.csv").touch()
        (self.daily / "2026-11-01.csv").write_text(self.final.read_text())
        (self.daily / "2026-10-26.csv").write_text(
            self.final.read_text().replace("2026-11-01T", "2026-10-26T")
        )
        dates = list(bt.replay_dates(self.root, "2026-27", {}))
        self.assertEqual(
            [x[0] for x in dates], [date(2026, 10, 25), date(2026, 10, 26)]
        )
        self.assertIsNone(dates[0][2])
        self.assertEqual(dates[1][2].cutoff, date(2026, 10, 26))

    def test_wrong_cutoff_fails_closed(self):
        (self.daily / "2026-10-26.csv").write_text(self.final.read_text())
        with self.assertRaisesRegex(ValueError, "cutoff"):
            list(bt.replay_dates(self.root, "2026-27", {}))

    def test_correction_selects_only_requested_week_and_checks_yahoo_wins(self):
        later = self.root / "correction.csv"
        later.write_text(
            self.final.read_text()
            + "\n"
            + FINAL.replace("2,a,", "3,a,").replace("2,b,", "3,b,")
        )
        final = bt.archived_final(self.final, 2, {2: later})
        self.assertEqual(list(bt.pairs(final.teams)), [("a", "b")])
        self.assertEqual(bt.observed(final.teams, "a", "b").tolist(), [1] * 8 + [-1])
        later.write_text(later.read_text().replace("5,8,2026", "5,9,2026"))
        with self.assertRaisesRegex(ValueError, "Yahoo"):
            bt.archived_final(self.final, 2, {2: later})

    def test_incomplete_pairs_rejected(self):
        with self.assertRaisesRegex(ValueError, "pairing"):
            list(bt.pairs({"a": SimpleNamespace(opponent_key="b")}))

    def test_tactical_keeps_actuals_and_ignores_availability(self):
        current = bt.snapshot(self.final)
        player = SimpleNamespace(
            player_id=1,
            games_remaining=2,
            availability=0.0,
            mean=np.ones(10),
            chol=np.zeros((10, 10)),
        )
        live = bt.simulate({"a": [player]}, current, "tactical", 20)["a"]
        alt = bt.simulate({"a": [player]}, current, "adjusted", 20)["a"]
        np.testing.assert_array_equal(live[:, 0], 16)
        np.testing.assert_array_equal(alt[:, 0], 8)
        np.testing.assert_array_equal(
            bt.simulate({"a": [player]}, None, "tactical", 20)["a"][:, 0], 8
        )


class TestScores(unittest.TestCase):
    def test_tie_and_no_pick(self):
        rows = [
            {"outcome": y, "tactical_win": p, "tactical_tie": t}
            for y, p, t in [(1, 0.8, 0.2), (-1, 0.5, 0), (0, 0.25, 0.5)]
        ]
        result = metrics.summarize(rows)
        self.assertEqual(result["decided"], 2)
        self.assertEqual(result["accuracy"], 0.75)
        self.assertAlmostEqual(result["brier"], (0.01 + 0.25) / 3)
        self.assertEqual(sum(b["n"] for b in metrics.calibration(rows)), 3)

    def test_published_replay(self):
        rows = metrics.load()
        live = [r for r in rows if r["stage"] == "live"]
        games = [r for r in live if r["target"] == "matchup"]
        self.assertEqual(len(games), 72)
        self.assertEqual(len({(r["week"], r["team"], r["other"]) for r in games}), 18)
        self.assertEqual(metrics.summarize(games)["correct"], 54)
        self.assertAlmostEqual(
            metrics.category_mae(live, "tactical"), 0.641158, places=5
        )
        self.assertEqual(len([r for r in rows if r["stage"] == "opening"]), 450)
        for row in rows:
            for model in ("tactical", "strategic", "adjusted"):
                p, t = float(row[model + "_win"]), float(row[model + "_tie"])
                self.assertTrue(0 <= p <= 1 and 0 <= t <= 1 and p + t <= 1.000001)


if __name__ == "__main__":
    unittest.main()
