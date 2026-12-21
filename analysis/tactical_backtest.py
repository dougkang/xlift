"""Replay CCSV snapshots with xLift's production simulation. See docs/tactical-accuracy.md."""

import argparse
import csv
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from ffmodel.adapters.matchup_csv.loader import file_period
from ffmodel.adapters.matchup_csv.parse import parse_matchups_csv
from ffmodel.adapters.roster_csv.match import match_rows
from ffmodel.adapters.roster_csv.parse import parse_roster_csv
from ffmodel.contract.db import get_engine
from ffmodel.core.model import build_projections
from ffmodel.core.model.availability import tag_multiplier
from ffmodel.core.model.fragility import dab_values
from ffmodel.core.scoring import get_format
from ffmodel.core.sim import (
    STRATEGIC,
    TACTICAL,
    actual_values,
    base_vector,
    category_values,
    matchup_odds,
    simulate_team,
    strategic_k,
    tactical_k,
)
from ffmodel.tools.impact_analysis.settings import (
    DEFAULT_ITERATIONS,
    DEFAULT_SEED,
    DEFAULT_WINDOW,
)
from sqlalchemy import text

FMT = get_format("9cat_h2h_each")
CATS = [c.key for c in FMT.categories]
DAY = timedelta(days=1)


@dataclass
class Snapshot:
    week: int
    start: date
    end: date
    cutoff: date
    teams: dict


def snapshot(path):
    # The production parser selects the latest week in a multi-week capture.
    rows, errors = parse_matchups_csv(path)
    if errors or not rows or not rows[0].period:
        raise ValueError(f"{path}: {errors or 'missing period or rows'}")
    with path.open(encoding="utf-8-sig") as f:
        times = {
            datetime.fromisoformat(r["captured_at"])
            for r in csv.DictReader(f)
            if int(r["week"]) == rows[0].week
        }
    if len(times) != 1:
        raise ValueError(f"Inconsistent capture times: {path}")
    stamp = times.pop()
    cutoff = stamp.date() - (DAY if stamp.hour < 12 else timedelta())
    start, end = file_period(*rows[0].period)
    return Snapshot(rows[0].week, start, end, cutoff, {r.team_key: r for r in rows})


def pairs(teams):
    for key, row in sorted(teams.items()):
        other = row.opponent_key
        if other not in teams or teams[other].opponent_key != key or key == other:
            raise ValueError(f"Missing reciprocal pairing for {key}")
        if key < other:
            yield key, other


def observed(teams, a, b):
    return FMT.compare(actual_values(teams[a], FMT), actual_values(teams[b], FMT))


def validate_final(final, path):
    if final.cutoff < final.end:
        raise ValueError(f"Unfinished week: {path}")
    with path.open(encoding="utf-8-sig") as f:
        wins = {
            r["team_id"]: int(r["cat_wins"])
            for r in csv.DictReader(f)
            if int(r["week"]) == final.week
        }
    for a, b in pairs(final.teams):
        result = observed(final.teams, a, b)
        if (int(sum(result > 0)), int(sum(result < 0))) != (wins[a], wins[b]):
            raise ValueError(f"Yahoo category totals disagree for {a}/{b}: {path}")


def archived_final(path, week, corrections):
    """Explicitly select a corrected final when an archive fails validation."""
    if week not in corrections:
        final = snapshot(path)
        validate_final(final, path)
        return final
    # A later capture can contain both the old final and a new week. Only use the
    # requested week as labels. Never feed this file into forecast_inputs.
    with corrections[week].open(encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if int(r["week"]) == week]
    if not rows:
        raise ValueError(f"No week {week} in {corrections[week]}")
    with TemporaryDirectory() as folder:
        selected = Path(folder) / "final.csv"
        with selected.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        final = snapshot(selected)
        validate_final(final, selected)
    return final


def replay_dates(root, season, corrections):
    archive = root / "archive" / season
    finals = {}
    for path in sorted(archive.glob("week-*/entry-*/raw-matchups.csv")):
        week = int(path.parents[1].name.split("-")[1])
        final = archived_final(path, week, corrections)
        if final.week != week:
            raise ValueError(f"Wrong archive week: {path}")
        finals[final.start] = final
    if not finals:
        raise ValueError(f"No archived finals in {archive}")
    roster_dir = root / "data/rosters"
    for start, final in sorted(finals.items()):
        # Only the published pairing is needed for an opener. No final totals enter the fit.
        before = start - DAY
        roster = roster_dir / f"{before}.csv"
        if roster.exists():
            yield before, roster, None, final
        for offset in range((final.end - start).days):
            day = start + offset * DAY
            capture = root / f"data/matchups/{day}.csv"
            if not capture.exists():
                continue
            current = snapshot(capture)
            if (
                current.cutoff != day
                or current.start != start
                or current.end != final.end
            ):
                raise ValueError(f"Unexpected cutoff or matchup window: {capture}")
            if current.week != final.week or set(pairs(current.teams)) != set(
                pairs(final.teams)
            ):
                raise ValueError(f"Changed matchups: {capture}")
            yield day, roster_dir / f"{day}.csv", current, final


def schedule(conn, start, end):
    # Reconstruct future membership from that day's Yahoo team, never future appearances.
    games = conn.execute(
        text("""
        SELECT h.abbreviation, a.abbreviation FROM game g
        JOIN nba_team h ON g.home_team_id=h.team_id JOIN nba_team a ON g.away_team_id=a.team_id
        WHERE g.season_type='regular' AND g.status IN ('scheduled','final')
          AND g.game_date BETWEEN :start AND :end
        """),
        {"start": start.isoformat(), "end": end.isoformat()},
    )
    counts = Counter(team for game in games for team in game)
    if not counts:
        raise ValueError(f"No NBA schedule for {start} to {end}")
    return counts


def forecast_inputs(conn, roster, cutoff, end, teams):
    rows, problems = parse_roster_csv(roster)
    ids, unresolved = match_rows(conn, rows, "yahoo")
    if problems or unresolved:
        raise ValueError(f"{roster}: {problems + unresolved}")
    if set(teams) != {row.team_key for row in rows} or len(set(ids.values())) != len(
        rows
    ):
        raise ValueError(f"Roster coverage or duplicate player: {roster}")
    active = defaultdict(list)
    last = conn.execute(
        text("""SELECT MAX(g.game_date) FROM game g
        JOIN player_game pg ON g.game_id=pg.game_id WHERE g.season_type='regular'""")
    ).scalar()
    if not last or last < end.isoformat():
        raise ValueError(f"NBA box scores stop at {last}, before period end {end}")
    counts = schedule(conn, cutoff + DAY, end)
    valid = set(conn.execute(text("SELECT abbreviation FROM nba_team")).scalars())
    proj = build_projections(
        conn,
        list(ids.values()),
        FMT,
        window=DEFAULT_WINDOW,
        as_of=cutoff,
        period=(cutoff + DAY, end),
    )
    dab = dab_values(conn, list(ids.values()), cutoff)
    audit = Counter()
    for row in rows:
        if row.slot != "active":
            continue
        if row.nba_team not in valid:
            raise ValueError(f"Unknown NBA team in {roster}, row {row.line_no}")
        pid = ids[row.line_no]
        p = proj[pid]
        n = counts[row.nba_team]
        audit["active"] += 1
        audit["without_fit"] += int(p.chol is None)
        audit["schedule_differences"] += int(n != p.games_remaining)
        active[row.team_key].append(
            replace(
                p, games_remaining=n, availability=dab[pid] * tag_multiplier(row.status)
            )
        )
    return active, audit


def adjusted_games(p, rng, iterations):
    """Exploratory alternative. Production tactical counts every scheduled game."""
    return rng.binomial(p.games_remaining, p.availability, size=iterations)


def simulate(active, current, method, iterations):
    values = {}
    strategic = method == "strategic"
    sampler = {
        "tactical": tactical_k,
        "adjusted": adjusted_games,
        "strategic": strategic_k(),
    }[method]
    for tid, key in enumerate(sorted(active)):
        base = (
            base_vector(current.teams[key], FMT) if current and not strategic else None
        )
        samples = simulate_team(
            tid,
            active[key],
            sampler,
            FMT,
            iterations=iterations,
            seed=DEFAULT_SEED,
            mode_code=STRATEGIC if strategic else TACTICAL,
            base=base,
        )
        values[key] = category_values(samples, FMT)
    return values


def predict(active, current, iterations):
    return {
        method: simulate(active, current, method, iterations)
        for method in ("tactical", "adjusted", "strategic")
    }


def rows_for_pair(values, current, final, cutoff, a, b):
    actual = observed(final.teams, a, b)
    lead = observed(current.teams, a, b) if current else np.zeros(len(CATS))
    outcomes = np.append(actual, FMT.matchup(actual))
    leading = np.append(lead, FMT.matchup(lead))
    odds = {}
    for method, samples in values.items():
        result = matchup_odds(1, samples[a], 2, samples[b], FMT)
        odds[method] = (*result.categories, result.matchup)
    for i, target in enumerate([*CATS, "matchup"]):
        row = {
            "week": final.week,
            "cutoff": cutoff.isoformat(),
            "days_left": (final.end - cutoff).days,
            "stage": "live" if current else "opening",
            "team": a,
            "other": b,
            "target": target,
            "outcome": int(outcomes[i]),
            "leader": int(leading[i]),
            "margin": int(lead.sum()),
        }
        for method, probs in odds.items():
            row[method + "_win"] = probs[i].win
            row[method + "_tie"] = probs[i].tie
        yield row


def participation_audit(conn, active, cutoff, end):
    """Post-forecast diagnostic only. Freeze today's roster and count later NBA appearances."""
    played = dict(
        conn.execute(
            text("""
        SELECT pg.player_id, COUNT(*) FROM player_game pg JOIN game g USING (game_id)
        WHERE g.season_type='regular' AND g.status='final' AND g.game_date BETWEEN :start AND :end
        GROUP BY pg.player_id
    """),
            {"start": (cutoff + DAY).isoformat(), "end": end.isoformat()},
        ).all()
    )
    fitted = [p for players in active.values() for p in players if p.chol is not None]
    return {
        "scheduled": sum(p.games_remaining for p in fitted),
        "adjusted": round(sum(p.games_remaining * p.availability for p in fitted), 2),
        "played": sum(played.get(p.player_id, 0) for p in fitted),
    }


def replay(conn, root, season, iterations, corrections):
    for cutoff, roster, current, final in replay_dates(root, season, corrections):
        active, audit = forecast_inputs(
            conn, roster, cutoff, final.end, final.teams.keys()
        )
        if set(active) != set(final.teams):
            raise ValueError(f"Team missing active players: {roster}")
        values = predict(active, current, iterations)
        audit.update(participation_audit(conn, active, cutoff, final.end))
        print(cutoff, dict(audit), file=sys.stderr, flush=True)
        for a, b in pairs(final.teams):
            yield from rows_for_pair(values, current, final, cutoff, a, b)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ccsv", type=Path)
    ap.add_argument("--season", default="2026-27")
    ap.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--corrected-final",
        action="append",
        default=[],
        metavar="WEEK=FILE",
        help="Use a later export as the verified outcome for a specific week",
    )
    args = ap.parse_args()
    corrections = {
        int(k): Path(v) for k, v in (arg.split("=", 1) for arg in args.corrected_final)
    }
    if args.iterations < 1000:
        ap.error("Use at least 1,000 iterations")
    with get_engine().connect() as conn:
        conn.exec_driver_sql("PRAGMA query_only=ON")
        rows = list(replay(conn, args.ccsv, args.season, args.iterations, corrections))
    if not rows:
        raise SystemExit("No eligible cutoffs")
    with args.out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
