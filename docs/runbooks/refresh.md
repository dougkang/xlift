[Handbook](../README.md) / Data operations

# First import and daily refresh

Use this runbook for a real league. For sample data use the [local fixture](local.md).
Run commands from the repository root in one Bash session. The NBA loader needs access
to stats.nba.com. The separate Yahoo capture project supplies the league CSVs.

## First import

1. Install dependencies as in the [quickstart](../../README.md#quickstart).
   Set these example values to match your league, export location and season. The API and
   every loader must use the same absolute database path. Back up an existing database
   [before replacing its current roster or matchup](recovery.md).

```bash
export CCSV_DIR="$HOME/dev/ccsv-rumble-page"
export LEAGUE_KEY="ccsv-2026"
export FFMODEL_DB_URL="sqlite:///$PWD/data/ffmodel.sqlite"
export SEASON="2026-27"
export SNAPSHOT="2026-11-18"
export ROSTERS="$CCSV_DIR/data/rosters.csv"
export MATCHUPS="$CCSV_DIR/data/matchups/$SNAPSHOT.csv"
```

2. Check the source files and import in dependency order. This example assumes both exports
   represent the end of the same day. Use the actual cutoff of each file if they differ.
   Choose `9cat_h2h_each` for leagues that count each category in the standings.
   Capacity is the active roster limit. Use your league's value.

```bash
(
  set -e
  test -s "$ROSTERS" && test -s "$MATCHUPS" || { echo "Check export paths" >&2; exit 1; }
  cd backend
  uv run ffm db migrate
  uv run ffm load nba
  uv run ffm load roster "$ROSTERS" --league-key "$LEAGUE_KEY" \
    --name "CCSV Rumble" --season "$SEASON" --format 9cat_h2h --capacity 10 --as-of "$SNAPSHOT"
  uv run ffm load matchups "$MATCHUPS" --league-key "$LEAGUE_KEY" --as-of "$SNAPSHOT"
  uv run ffm runs --limit 3
)
```

The default NBA load fetches the current and previous regular seasons. For an older season,
use `uv run ffm load nba --season "$SEASON"` from `backend/` and load the preceding season
too if needed for history. The roster requires an existing season. Matchups require teams
from that roster. Strategic analysis can run without matchups.

## Daily refresh

The [daily script](../../scripts/daily_update.sh) reads `CCSV_DIR`, `LEAGUE_KEY` and
`FFMODEL_DB_URL`. Its capture step expects the external project on macOS and a signed-in
Chrome window open to the correct league. The capture tool uses Apple Events. If the
exports already exist, skip capture and use the files directly.

| From the repository root | What will happen |
| --- | --- |
| `scripts/daily_update.sh --skip-capture --dry-run` | Print the resolved commands for existing exports. Check the paths and key. |
| `scripts/daily_update.sh` | Capture, incrementally load NBA data, replace roster and matchup, print run history. |
| `scripts/daily_update.sh --skip-capture` | Refresh NBA data and use files already on disk. |
| `scripts/daily_update.sh --skip-capture --skip-nba` | Reload both CSVs only. NBA history and schedule stay as they were. |

The script picks the last date-shaped filename in sorted order under `data/matchups/`.
**Check the date before loading.** A stale or future-dated file can be selected. With no
matching file, the script can exit during discovery even in dry-run mode because of Bash
`pipefail`. For a legacy `data/matchups.csv`, set `MATCHUPS="$CCSV_DIR/data/matchups.csv"`
and use the explicit loader commands above. The script chooses its own file.

### Dates that affect results

- Without `--as-of` each CSV uses its own local modification time. Before noon means the
  previous day. Copying a file can change the inferred date. Supply `--as-of` on replay.
- The matchup period comes from `week_start` and a valid Sunday `week_end`, including
  two-week periods. Other end days fall back to the Sunday of the start week. With no
  period data the loader uses the Monday–Sunday week containing the cutoff.
- To correct period metadata, rerun the matchup command with both `--period-start YYYY-MM-DD`
  and `--period-end YYYY-MM-DD`. Verify those dates against the scoreboard first.
- The roster CLI infers the season from the cutoff when `--season` is omitted.
  Use explicit commands at season boundaries and for historical replays.

## Refresh consistency

The three loads commit separately. NBA data can commit in several batches. Each CSV validates
its own replacement as a unit. A rejected matchup can leave a new roster beside old totals.
Wait for the final successful load before judging results.

On builds using `MAX(run_id)`, a request during loading can cache older data under the new run.
If dates or projections remain stale, restart the server after the refresh and repeat the
same request. Builds with [PR #31](https://github.com/dougkang/xlift/pull/31) use a committed
revision per batch. Even then, the entire daily sequence is not one transaction.

## Verify before relying on the results

1. Run `(cd backend && uv run ffm --json runs --limit 6)`. Confirm the intended sources,
   scope, finish times and `succeeded` outcomes. Zero changed rows can be a valid rerun.
2. Check the matchup loader's week, date range, cutoff and pairings. Compare at least one
   team's points and shooting totals with the export. Use the [read-only audit](troubleshooting.md#inspect-the-database).
3. In [league detail](../api.md), confirm the team count, scoring format, freshness and
   `current_matchup`. Check one impacted player and one tactical opponent in the UI.
4. On failure, stop at the failing stage. Preserve the CSV and run ID, then follow
   [troubleshooting](troubleshooting.md). Rerun the corrected stage and any dependent stages.

Input references are the [roster contract](../../specs/001-league-data-schema/contracts/roster-csv.md)
and [matchup parser](../../backend/src/ffmodel/adapters/matchup_csv/parse.py).
