[Handbook](../README.md) / Troubleshooting

# Troubleshoot a league

Start with the first unexpected input. A successful HTTP response proves the server answered.
It says little about which league, week or data revision it used.

## Inspect the database

Run this from the repository root. Change `DB_FILE` if the server uses a custom URL. This audit
opens the file read-only and fails if the path is wrong. It uses tables introduced by schema v2.
Run reports can contain names and local paths. Redact those before sharing.

```bash
export DB_FILE="$PWD/data/ffmodel.sqlite"
python3 - "$DB_FILE" <<'PY'
from pathlib import Path
import sqlite3
import sys

path = Path(sys.argv[1]).resolve(strict=True)
db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
db.row_factory = sqlite3.Row
print(path)
for sql in [
    "SELECT max(version) AS schema_version FROM schema_migrations",
    """SELECT run_id, source, outcome, finished_at, report
       FROM load_run ORDER BY run_id DESC LIMIT 6""",
    """SELECT l.league_key, l.season_id, l.scoring_format_id, m.week,
              m.period_start, m.period_end, m.as_of, m.run_id
       FROM fantasy_league l LEFT JOIN matchup_state m USING (league_id)""",
    """SELECT l.league_key, t.name, o.name AS opponent, m.pts, m.fgm, m.fga, m.ftm, m.fta
       FROM matchup_team m JOIN fantasy_league l USING (league_id)
       JOIN fantasy_team t ON t.fantasy_team_id=m.fantasy_team_id
       JOIN fantasy_team o ON o.fantasy_team_id=m.opponent_team_id
       ORDER BY l.league_key, t.name""",
]:
    for row in db.execute(sql):
        print(dict(row))
db.close()
PY
```

Cross-check the database league key and week with the API's numeric league ID and
`current_matchup`. A missing matchup yields null fields in the third query.

## Choose the failing stage

| Symptom | First check | Recovery and verification |
| --- | --- | --- |
| Server starts but league list is empty | Compare `FFMODEL_DB_URL` in the loader and server terminals. Check for an unintended new file. | Use one absolute URL, restart, then compare `/api/leagues` with the audit. |
| API works but `/` returns 404 | Look for `frontend/dist/index.html`. | Build the frontend, then restart `ffm serve` or use Vite. |
| Daily command stops before NBA output | Check the directory, capture result and dated matchup filenames. | Use the [explicit import commands](refresh.md#first-import) for a legacy CSV. Verify the loaded matchup run ID. |
| NBA load fails or stalls | Inspect the first error and most recent NBA run. Some cloud networks cannot reach NBA Stats. | Retry from a working network. Incremental loads can resume after partial commits. For historical corrections rerun the affected season with `--full`. Check the new finish time. |
| Roster reports `NO_SEASON` or `OVER_CAP` | Check the cutoff, season, active slots and configured capacity. | Load the correct NBA season or correct the roster inputs. Compare active counts against league rules before retrying. |
| Player is ambiguous or unresolved | Read the row and candidate list. | [Confirm the player](#confirm-a-player-match), then reload the same export. |
| Tactical is unavailable or the week is wrong | Check `matchup_state`, team IDs and the local file cutoff. | Load the roster first, then the correct matchup file. Confirm reciprocal opponents and period dates. |
| Totals look stale after a successful run | Compare the three freshness dates, audit output and API response. | Wait for all stages, restart the API if needed, then rerun a pinned request. See [refresh consistency](refresh.md#refresh-consistency). |
| A move disappears or an analysis returns 422 | Record the request before changing anything. Inspect `detail.move_index` and the latest roster. | Reapply the valid moves in order against the current snapshot. Confirm the picker and analysis receive identical moves. |
| Player Analysis disagrees with Impact | Check the selected team, window, fragility and date. Player Analysis uses the imported roster. | Compare the same player in the strategic picker with an empty move list. Compare weekly xLift separately from tactical odds. |
| Database locked or integrity check fails | Check for concurrent loaders and available storage. | Let an active writer finish. If integrity fails, stop writes and [restore a verified copy](recovery.md). Preserve SQLite sidecar files. |

## Confirm a player match

From `backend/` run `uv run ffm players search "Doncic"` with the player's surname.
The number in brackets is the internal player ID. Check the name and team against the
source row, accounting for trades. If the evidence is ambiguous, leave the row unresolved.

After confirming the identity, use the exact command printed by the loader. Its form is
`uv run ffm roster resolve --source yahoo EXTERNAL_ID PLAYER_ID`. This persists a mapping
for future imports. Rerun the roster load with the original cutoff and confirm the team,
slot and status before loading matchups.

## Interpret a stopped import

- `rejected` means CSV validation failed. The previous snapshot for that stage remains.
  The loader exits with code 2. Argument parsing can also exit with 2, so check the run log.
- `failed` means a loader raised an error. Inspect the report. Earlier NBA batches may
  already have committed.
- `running` with no finish time may indicate a live loader or an interrupted process.
  Confirm the process has stopped before retrying. Preserve the record for diagnosis.

When reporting a persistent problem, include the Git revision, schema version, run IDs,
cutoff and period, anonymized request, HTTP status and expected versus observed result.
A minimal reproduction using [fixture data](local.md) is preferable to posting raw exports.
