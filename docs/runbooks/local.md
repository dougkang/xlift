[Handbook](../README.md) / Local setup

# Run a league without live data

Use the repository's synthetic league to explore the UI or reproduce a bug. The import below
uses a new temporary directory and refuses to seed an existing file. Installing dependencies
may need internet access. The fixture itself requires no accounts or network.

## Install and build

Use [uv](https://docs.astral.sh/uv/) for Python and Node 22 LTS for the frontend.
From the repository root, run each block in the same Bash session.

```bash
(cd backend && uv sync --frozen)
(cd frontend && npm ci && npm run build)
```

## Seed a disposable database

```bash
export XLIFT_DEMO="$(mktemp -d)"
export FFMODEL_DB_URL="sqlite:///$XLIFT_DEMO/demo.sqlite"
printf 'Demo database %s\n' "$FFMODEL_DB_URL"
(
  cd backend || exit 1
  uv run python - <<'PY'
import os
from pathlib import Path
from ffmodel.contract.db import get_engine
from ffmodel.contract.migrate import migrate
from tests.fixtures.impact_dataset import IMPACT_TODAY, load_impact_fixture, load_matchup_state

path = Path(os.environ["XLIFT_DEMO"]).resolve() / "demo.sqlite"
path.touch(exist_ok=False)
engine = get_engine(f"sqlite:///{path}")
migrate(engine)
with engine.begin() as conn:
    load_impact_fixture(conn)
    load_matchup_state(conn, as_of=IMPACT_TODAY)
print("Fixture date", IMPACT_TODAY)
PY
)
```

Expect `Fixture date 2026-11-18`. If seeding fails, fix the error and rerun the entire block
to get a fresh directory. Keep the printed database URL for other terminals.

## Start and check

```bash
(cd backend && uv run ffm serve)
```

In another terminal, open [the UI](http://127.0.0.1:8000/) or use the
[API smoke test](../api.md#fixture-smoke-test). Expect four teams in league 1 and a current
matchup. The UI uses the machine's date for player history. Use the pinned API example for
repeatable numbers, especially when the fixture season is in the future.

To edit the UI, keep the backend running and run `(cd frontend && npm run dev)` from the
root in another terminal. Open [Vite](http://localhost:5173). Changes to the production UI
require a rebuild. Restart the API if the build directory did not exist at server startup.

## Return to your league

Stop the demo server with Ctrl+C. In the original shell, run `unset FFMODEL_DB_URL XLIFT_DEMO`
to return to the default path, or restore your previous custom database URL. Start a fresh
browser session to avoid carrying over fixture IDs. Follow [first import](refresh.md) for real data.
