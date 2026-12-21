"""Score the paired predictions written by tactical_backtest.py, with no NBA database needed."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

DEFAULT = Path(__file__).with_name("tactical_ccsv.csv")
METHODS = ("tactical", "adjusted", "strategic", "leader", "coin")


def load(path=DEFAULT):
    with path.open() as f:
        rows = list(csv.DictReader(f))

    # Add a frozen strategic baseline for matched weeks only.
    def identity(r):
        return r["week"], r["team"], r["other"], r["target"]

    opening = {identity(r): r for r in rows if r["stage"] == "opening"}
    for r in rows:
        if identity(r) in opening:
            for field in ("win", "tie"):
                r["preweek_" + field] = opening[identity(r)]["strategic_" + field]
    return rows


def probabilities(rows, method):
    if method == "leader":
        return np.array([(int(r["leader"]) + 1) / 2 for r in rows])
    if method == "coin":
        return np.full(len(rows), 0.5)
    return np.array(
        [float(r[method + "_win"]) + 0.5 * float(r[method + "_tie"]) for r in rows]
    )


def targets(rows):
    return np.array([(int(r["outcome"]) + 1) / 2 for r in rows])


def groups(rows, key):
    out = defaultdict(list)
    for row in rows:
        out[key(row)].append(row)
    return out


def summarize(rows, method="tactical"):
    p, y = probabilities(rows, method), targets(rows)
    decided = y != 0.5
    correct = (np.sign(p - 0.5) * (y - 0.5) + 0.5)[decided].sum()
    n = int(decided.sum())
    return {
        "n": len(rows),
        "decided": n,
        "correct": float(correct),
        "accuracy": float(correct / n) if n else None,
        "brier": float(np.mean((p - y) ** 2)),
    }


def category_mae(rows, method):
    cats = [r for r in rows if r["target"] != "matchup"]
    games = groups(cats, lambda r: (r["cutoff"], r["team"], r["other"]))
    errors = []
    for group in games.values():
        if len({r["target"] for r in group}) != 9 or len(group) != 9:
            raise ValueError("Expected nine distinct categories")
        errors.append(abs(sum(probabilities(group, method)) - sum(targets(group))))
    return float(np.mean(errors))


def calibration(rows, method="tactical"):
    p, y = probabilities(rows, method), targets(rows)
    confidence = np.maximum(p, 1 - p)
    credit = np.where(p > 0.5, y, np.where(p < 0.5, 1 - y, 0.5))
    for low in (50, 60, 70, 80, 90):
        mask = (confidence >= low / 100) & (
            (confidence < (low + 10) / 100) | (low == 90)
        )
        if mask.any():
            yield {
                "bucket": f"{low}–{low + 10}%",
                "n": int(mask.sum()),
                "predicted": float(confidence[mask].mean()),
                "observed": float(credit[mask].mean()),
            }


def cluster_interval(rows, other=None):
    """Descriptive 95% interval resampling whole week-pair trajectories, including categories."""
    parts = groups(rows, lambda r: (r["week"], r["team"], r["other"]))
    totals = []
    for part in parts.values():
        y = targets(part)
        error = (probabilities(part, "tactical") - y) ** 2
        if other:
            error -= (probabilities(part, other) - y) ** 2
        totals.append((sum(error), len(part)))
    idx = np.random.default_rng(20261023).integers(
        len(totals), size=(10000, len(totals))
    )
    sample = np.array(totals)[idx].sum(axis=1)
    return tuple(
        float(v) for v in np.quantile(sample[:, 0] / sample[:, 1], [0.025, 0.975])
    )


def outright_brier(rows):
    """Score the literal P(win) from the UI for both sides. A draw wins for neither."""
    errors = []
    for row in rows:
        win, tie = float(row["tactical_win"]), float(row["tactical_tie"])
        actual = int(row["outcome"])
        errors.append(
            ((win - (actual > 0)) ** 2 + (1 - win - tie - (actual < 0)) ** 2) / 2
        )
    return float(np.mean(errors))


def report(rows):
    for stage, subset in groups(rows, lambda r: r["stage"]).items():
        print(stage)
        games = [r for r in subset if r["target"] == "matchup"]
        cats = [r for r in subset if r["target"] != "matchup"]
        print("Outright win Brier", outright_brier(games))
        methods = list(METHODS)
        if stage == "live" and all("preweek_win" in r for r in subset):
            methods.append("preweek")
        for method in methods:
            print(
                method,
                summarize(games, method),
                summarize(cats, method),
                category_mae(subset, method),
            )
        for key, fn in [
            ("week", lambda r: r["week"]),
            ("cutoff", lambda r: r["cutoff"]),
            ("margin", lambda r: "close" if abs(int(r["margin"])) <= 1 else "wide"),
        ]:
            for label, group in groups(subset, fn).items():
                print(
                    key,
                    label,
                    summarize([r for r in group if r["target"] == "matchup"]),
                    summarize([r for r in group if r["target"] != "matchup"]),
                    category_mae(group, "tactical"),
                )
        for cat, part in groups(cats, lambda r: r["target"]).items():
            print(cat, summarize(part), summarize(part, "adjusted")["brier"])
        for label, part in [("matchup", games), ("category", cats)]:
            print(label, list(calibration(part)))
            for other in [None, "adjusted", "strategic", "leader"]:
                print("Brier interval", label, other, cluster_interval(part, other))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=DEFAULT)
    report(load(parser.parse_args().csv))
