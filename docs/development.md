[Handbook](README.md) / Contributing

# Change and verify xLift

Start with [the system map](architecture.md) and the [project principles](../.specify/memory/constitution.md).
Choose the smallest test that reproduces the behavior, then exercise the boundary where
the result is consumed.

## Checks by change

| Change | First check | Also verify |
| --- | --- | --- |
| CSV validation or mapping | [Roster loader tests](../backend/tests/integration/test_roster_loader.py) or [matchup imports](../backend/tests/integration/test_matchup_load.py) | Rejections preserve the previous snapshot. Repeating an import does not duplicate records. |
| Schema or caches | [Schema tests](../backend/tests/contract/test_schema.py) and [league API](../backend/tests/integration/test_api_leagues.py) | Rehearse migration on a copy, rerun it, and compare warm and cold analysis after a refresh. |
| Model or availability | [Projection fixtures](../backend/tests/integration/test_projection_db.py) and [fragility](../backend/tests/integration/test_fragility.py) | Include short histories, missing games and fit windows shorter than 15. |
| xLift or trades | [Leaderboard](../backend/tests/integration/test_leaderboard.py) and [trade tests](../backend/tests/integration/test_trades.py) | Verify the same settings in the picker. Check per-category totals and both sides of each swap. |
| Routes or response models | [API tests](../backend/tests/integration) and [HTTP smoke test](api.md#fixture-smoke-test) | Regenerate client types and review the diff. |
| Browser state | [Shell](../frontend/tests/shell.test.tsx), [moves](../frontend/tests/moves.test.tsx) and [focus](../frontend/tests/focus.test.tsx) | Switch teams, tools and leagues. Reorder network responses and restore a saved session. |

Run these from the repository root. The default backend suite uses local fixtures. Some test
environments still need working DNS for the mocked socket guard. Live, slow and snapshot tests
are excluded by default.

```bash
(
  set -e
  cd backend
  uv sync --frozen
  uv run ruff check src tests
  uv run lint-imports
  uv run pytest -q
)
(
  set -e
  cd frontend
  npm ci
  npm test
  npm run build
)
git status --short
```

The frontend build can update tracked TypeScript build metadata. Review generated changes
separately from source changes. To run real-source or real-database checks, read
[backend test instructions](../backend/README.md#tests) and select the intended database first.

## Change an API response

1. Update [schemas](../backend/src/ffmodel/api/schemas.py), the route and its integration tests.
2. Start the new API on port 8000 against a [disposable league](runbooks/local.md).
   Run `(cd frontend && npm run gen:api)`. The generator reads the running OpenAPI document.
3. If the test payloads changed, run
   `(cd backend && uv run python -m tests.fixtures.export_frontend_fixtures)` and inspect
   the generated JSON. This writes the frontend fixtures.
4. Verify [the typed client](../frontend/src/api/client.ts), affected components, all
   frontend tests and the production build.

## Investigate a numerical difference

Capture the input snapshot, code revision, dependency lock, analysis date, mode, scoring
format, moves, window, fragility, iterations and seed. Reproduce a single team and category.
Check games played and team games first, then the projected line, category totals, weekly
spread and final result. A timing or ordering change can obscure the first divergence.

For example, [7442358](https://github.com/dougkang/xlift/commit/7442358) changed dAB weights
and added recent participation. To compare older fixtures, hold their original coefficients
fixed and test the current fit separately. Keep IDs, ordering and classifications exact.
Use a documented tolerance for floating-point noise. Never regenerate baselines solely
to make an unexplained difference disappear. Tests marked `snapshot` can overwrite fixtures.

## Maintain the diagrams

The handbook embeds SVG files so diagrams work on GitHub and offline. Edit the
[Graphviz sources](diagrams), then regenerate from the repository root with Graphviz installed.

```bash
for source in docs/diagrams/*.dot; do
  dot -Tsvg "$source" -o "${source%.dot}.svg" || break
done
git diff --check
```

Review each image at normal reading width. Keep the prose useful when images are unavailable.
When a route, CLI option, cache key or migration changes, update its runbook and rerun the
corresponding fixture example.
