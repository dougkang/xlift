# ffmodel backend

[Handbook](../docs/README.md) · [Architecture](../docs/architecture.md) ·
[API examples](../docs/api.md) · [Backup and recovery](../docs/runbooks/recovery.md)

The Python package supplies both tools, the SQLite data contract and the loaders.
The CLI and HTTP server share the database selected by `FFMODEL_DB_URL`.

```text
src/ffmodel/
  contract/   schema, migrations, connection, name normalization   (imports nothing else)
  adapters/   NBA, roster and matchup imports
  core/       data, scoring, model, sim, scenario, value, cache
  tools/      impact_analysis and player_analysis
  api/        FastAPI app                                           (thin routes)
  cli.py      `ffm`
```

## Setup

```bash
cd backend
uv sync
```

The database location comes from `FFMODEL_DB_URL`. The default is
`sqlite:///<repo>/data/ffmodel.sqlite`, which is git-ignored.

## Commands

Use `uv run ffm --help` and subcommand help for current options. See the
[refresh runbook](../docs/runbooks/refresh.md) for the complete import order.

```bash
uv run ffm db migrate                         # apply schema migrations
uv run ffm load nba                           # current + previous regular seasons (incremental)
uv run ffm load roster ~/dev/ccsv-rumble-page/data/rosters.csv \
    --league-key ccsv-2026 --name "CCSV Rumble" --season 2026-27 --capacity 10
uv run ffm load matchups path/to/matchups.csv --league-key ccsv-2026
# After verifying both IDs, follow the resolution command printed by the loader.
uv run ffm players search doncic
uv run ffm runs
uv run ffm serve --port 8000 --reload     # API (+ built frontend, if present)
```

- **Network:** stats.nba.com blocks many cloud and data-center IPs. Run `ffm load nba` from a home
  or office network.
- **Regular season only (FR-012):** postseason, preseason and All-Star games are never loaded or
  counted.

## API

Run `uv run ffm serve` for the [interactive API reference](http://localhost:8000/docs).

- `GET /api/health`
- `GET /api/leagues`, `GET /api/leagues/{id}`
- `POST /api/impact/analyze`: settings + moves → full analysis (strategic or tactical)
- `POST /api/impact/players`: the player picker with move eligibility
- `POST /api/player-analysis/leaderboard` ranks players for a team or the league
- `POST /api/player-analysis/trades` finds balanced one-for-one trades

Requests are stateless. Hypothetical moves travel in every request and never touch the database.
When moves are present, `analyze` also returns `changes`: every displayed value compared with the
original (no-moves) roster under the same settings. Each change is rounded to display precision
and classified better, worse or neutral. The original is cached per settings, and untouched teams
reuse its simulations. See
[003 contracts/api.md](../specs/003-move-impact-diff/contracts/api.md).
The default simulation is 25,000 iterations with a fixed seed.

## Tests

```bash
uv run pytest            # offline: fixture DB + recorded nba_api responses, network blocked
uv run pytest -m live    # 001 real-source checks (load speed, totals, schedule)
uv run pytest -m slow    # 002 real-league checks: <2 s per analysis, seed stability ≤3 points
uv run lint-imports      # layering: contract ← adapters / core ← tools ← api
uv run ruff check src tests
```

To refresh the recorded `nba_api` responses, run
`uv run python -m tests.fixtures.nba_api.record` (needs network).
