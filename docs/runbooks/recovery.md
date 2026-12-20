[Handbook](../README.md) / Recovery

# Back up, upgrade and restore SQLite

Use this before a schema change, a bulk reload or recovery from a bad import.
The examples use Python 3's SQLite backup API and create new files. They leave the source
database in place. Use a private backup directory with enough space for two database copies.

## Take a verified backup

Run from the repository root. Set `DB_FILE` to the actual file used by the server.
Pause scheduled loads and wait for active ones to finish so the backup represents a complete
refresh. Save the original exports and the deployed Git revision alongside the backup.

```bash
export DB_FILE="$PWD/data/ffmodel.sqlite"
export BACKUP_DIR="$HOME/xlift-backups"
export BACKUP_FILE="$BACKUP_DIR/league-$(date -u +%Y%m%dT%H%M%SZ).sqlite"
umask 077
mkdir -p "$BACKUP_DIR"
git rev-parse HEAD
```

Use this function for both backup and restore in the same Bash session. It opens the source
read-only, refuses an existing destination and checks the resulting copy. If verification
fails, keep the failed copy separate and choose a new filename for the next attempt.

```bash
xlift_verified_copy() {
  python3 - "$1" "$2" <<'PY'
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

source, target = map(Path, sys.argv[1:])
with closing(sqlite3.connect(source.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as src:
    version = src.execute("SELECT max(version) FROM schema_migrations").fetchone()[0]
    if not version:
        raise SystemExit("Missing schema version")
    target.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise SystemExit("Integrity check failed")
        if dst.execute("PRAGMA foreign_key_check").fetchone():
            raise SystemExit("Foreign key check failed")
        leagues = dst.execute("SELECT league_key FROM fantasy_league ORDER BY league_key").fetchall()
        print("Verified", target, "schema", version, "leagues", leagues)
PY
}
xlift_verified_copy "$DB_FILE" "$BACKUP_FILE"
```

Confirm the printed league keys and schema version. Integrity checks catch structural problems.
They cannot tell whether the matchup totals are correct.

## Rehearse an upgrade or restore

Choose a verified `BACKUP_FILE` and use the code version you intend to deploy. Use the
previous release for rollback. The server applies migrations at startup, as do many CLI
commands. Run this rehearsal on a fresh copy.

```bash
export RESTORE_DIR="$(mktemp -d)"
export RESTORE_FILE="$RESTORE_DIR/recovered.sqlite"
xlift_verified_copy "$BACKUP_FILE" "$RESTORE_FILE" && (
  set -e
  export FFMODEL_DB_URL="sqlite:///$RESTORE_FILE"
  cd backend
  uv sync --frozen
  uv run ffm db version
  uv run ffm db migrate
  uv run ffm db version
  uv run ffm runs --limit 5
  uv run ffm serve --port 8010
)
```

Check [health](http://127.0.0.1:8010/api/health) and [leagues](http://127.0.0.1:8010/api/leagues).
Use the actual IDs to verify one strategic result and the current matchup if available.
The target schema should equal the latest numbered [migration](../../backend/src/ffmodel/contract/migrations)
in this checkout. Press Ctrl+C to stop the rehearsal.

## Switch over or roll back

1. Stop the server and pause all writers. Keep the original database, any SQLite sidecar
   files and the verified backup together. Record the old database URL.
2. For recovery, copy the verified rehearsal database to a **new durable path**.
   For a normal upgrade, use the freshly backed-up production database with the new release.
   Avoid running a live service from the temporary rehearsal directory.

```bash
export RECOVERED="$PWD/data/recovered-$(date -u +%Y%m%dT%H%M%SZ).sqlite"
xlift_verified_copy "$RESTORE_FILE" "$RECOVERED" && export FFMODEL_DB_URL="sqlite:///$RECOVERED"
```

3. Set the selected URL in the server and every loader environment. Start matching versions
   of both. In `backend/` run `uv run ffm db migrate` and `uv run ffm serve`. A migration
   rerun on the target version should report no pending migrations.
4. Verify [freshness and pairings](refresh.md#verify-before-relying-on-the-results).
   Resume scheduled loads only when the selected league and snapshot are correct.
5. If verification fails, stop the processes, return to the previous code and restore its
   pre-upgrade backup into another fresh file. Point both processes there. Reconcile any
   exports collected since that backup before resuming writes.

There is no down-migration command. If deploying [the revision migration](https://github.com/dougkang/xlift/pull/31),
upgrade the server and loaders together. A loader running the earlier code cannot advance
the new revision counter.
