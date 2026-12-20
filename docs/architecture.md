[Handbook](README.md) / Architecture

# From a box score to a roster decision

The CLI imports data. A local FastAPI process reads it to answer questions from the React UI.
The only durable state shared by those processes is SQLite. An analysis request can run offline
once the inputs exist.

![NBA and Yahoo inputs feed the CLI. FastAPI reads SQLite and serves React directly or through Vite.](diagrams/system.svg)

The dashed route is for development. [Vite](../frontend/vite.config.ts) serves the UI on 5173
and proxies `/api` to 8000. For a single server, [create_app](../backend/src/ffmodel/api/app.py)
applies migrations, registers the routes and mounts `frontend/dist` at startup if it exists.
The browser uses hash routes `#/` and `#/player-analysis`. It never needs a server route for
the page name.

## What survives a restart

![Selected SQLite relationships, with arrows from parent records to records that reference them.](diagrams/data.svg)

Arrows point from a parent to a referencing table. The diagram omits mapping tables, managers
and some secondary keys. The [SQL migrations](../backend/src/ffmodel/contract/migrations) define
the complete constraints.

| State | Lifetime and owner | Consequence |
| --- | --- | --- |
| Schedule and box scores | NBA loader, across seasons | An appearance comes from `player_game`. Team games come from the schedule and player stints, so missed games count. |
| External IDs | Source and external key mapped to an internal ID | A confirmed Yahoo match survives the next import. API requests use internal IDs. |
| Rosters and player status | CSV loader | An accepted roster replaces the league's current roster. Keep source exports for historical replay. |
| Matchup totals | One `matchup_state` per league, one `matchup_team` per side | Reimporting replaces the current week, including pairings and totals. |
| Run history | `load_run` | Records outcomes and counts. A run record alone cannot reconstruct the old roster. |
| Settings and moves | [Browser session](../frontend/src/state/scenario.ts) | A refresh can restore hypothetical edits. Reset removes them. Switching tools preserves shared settings. |
| Fits, spreads and simulations | [Core cache](../backend/src/ffmodel/core/cache.py) and [Impact cache](../backend/src/ffmodel/tools/impact_analysis/cache.py) | Process-local. A restart discards them. See [refresh consistency](runbooks/refresh.md#refresh-consistency). |

## How a request becomes a prediction

![Impact replays moves. Player Analysis uses the original league. Projections feed strategic sampling, tactical totals and xLift valuation.](diagrams/analysis.svg)

1. [Routes](../backend/src/ffmodel/api/routes.py) validate the request against
   [Pydantic schemas](../backend/src/ffmodel/api/schemas.py). The selected tool reads a league
   snapshot. Impact replays the complete ordered list of moves on an in-memory
   [scenario](../backend/src/ffmodel/core/scenario/scenario.py).
2. [Projection building](../backend/src/ffmodel/core/model/projection.py) reads regular-season
   appearances through the analysis date. The [fit](../backend/src/ffmodel/core/model/fit.py)
   weights recent games more heavily, estimates covariance and shrinks eligible means toward
   a shared prior. The [fragility setting](../backend/src/ffmodel/core/model/fragility.py)
   supplies expected participation.
3. **Strategic** samples weekly game counts (three opportunities by default) using each player's availability.
   **Tactical** takes the opponent and period from the imported matchup, adds simulated games
   after its cutoff to the totals already earned, and uses the remaining schedule for game
   counts. The analysis date controls history. The export date controls which games are already
   counted. Changing one does not rewrite the other.
4. The [engine](../backend/src/ffmodel/core/sim/engine.py) seeds each player's draws by seed,
   player ID and mode. Comparisons reuse those streams so unchanged players contribute the
   same random draws. The [format](../backend/src/ffmodel/core/scoring/nine_cat.py) sums
   makes and attempts before dividing, rewards fewer turnovers, and distinguishes one result
   per matchup (`9cat_h2h`) from one per category (`9cat_h2h_each`).
5. [Impact Analysis](../backend/src/ffmodel/tools/impact_analysis/analysis.py) compares moves
   with a no-move baseline under the same settings. The UI renders the returned deltas.
   Strategic opponent focus changes the comparison while reusing the simulation.

## Why xLift and matchup odds can disagree

Suppose a free agent projects well over a full week but has no games left this week.
Their weekly xLift can be positive while adding them contributes nothing to the remaining
schedule. Dropping a player with games left could even hurt the current matchup.

[Valuation](../backend/src/ffmodel/core/value/scenario.py) multiplies per-game means by
availability and games per period. It estimates weekly category spreads from seeded simulations.
[The xLift calculation](../backend/src/ffmodel/core/value/xlift.py) then sums changes in
expected category wins over opponents. A candidate fills an open slot or replaces the weakest
active line. An owned player's value measures the loss from replacing them with that baseline.
These totals depend on the roster and league size.

[Trade Finder](../backend/src/ffmodel/tools/player_analysis/trades.py) updates both teams
in each projected active-player swap, including their matchup against one another. It requires
a gain of at least 0.005 for each side, then maximizes the smaller gain before considering
combined gain and names. An empty suggestion means no pair cleared both thresholds.

## Where to change behavior

| Concern | Start in | Boundary |
| --- | --- | --- |
| Provider payloads and matching | [adapters](../backend/src/ffmodel/adapters) | Translate inputs into the SQL contract. The CLI wires loaders to the application. |
| Stored facts | [contract](../backend/src/ffmodel/contract) and [core/data](../backend/src/ffmodel/core/data) | Add migrations and read functions together. |
| Simulation or scoring | [sim](../backend/src/ffmodel/core/sim) and [scoring](../backend/src/ffmodel/core/scoring) | Keep numerical kernels independent of the database. |
| Tool-specific policy | [tools](../backend/src/ffmodel/tools) | Share common math through core. Keep the two tools independent. |
| Display and interaction | [Shell](../frontend/src/Shell.tsx) and [client](../frontend/src/api/client.ts) | Send requests, manage session state and render typed results. |

See [contributor checks](development.md) for the tests that enforce these boundaries.
