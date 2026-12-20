# xLift handbook

xLift answers two questions for a nine-category fantasy basketball league. **Impact Analysis**
tests a sequence of roster moves. **Player Analysis** ranks players and looks for trades using
the imported league. Neither tool submits transactions to Yahoo.

![The loaders write one SQLite database. Both browser tools use FastAPI to analyze it.](diagrams/system.svg)

## Start here

| I want to… | Go to |
| --- | --- |
| Try both tools without Yahoo or NBA access | [Run a local fixture league](runbooks/local.md) |
| Import my league or refresh yesterday's results | [First import and daily refresh](runbooks/refresh.md) |
| Fix stale totals, missing players or a failed import | [Troubleshooting](runbooks/troubleshooting.md) |
| Back up, upgrade or recover the database | [Backup and recovery](runbooks/recovery.md) |
| Trace a prediction from source to screen | [Architecture and data model](architecture.md) |
| Reproduce a result outside the browser | [API examples](api.md) |
| Change a model, API or UI safely | [Contributor checks](development.md) |

## Read the results

- [League rules and vocabulary](overview.md) introduces the scoring categories.
- [Impact Analysis](tool1-impact-analysis.md) explains projections, scenarios and the xLift baseline.
- [Player Analysis](tool2-player-comparison.md) covers the leaderboard and trade finder.
- [Weekly availability backtest](weekly-availability-backtest.md) explains the evidence behind dAB.
- [Visual style](style.md) defines the meaning of color, labels and chart conventions.

The repository is xLift. The Python package is `ffmodel`, its command is `ffm`, and the API
identifies itself as FF-Model. Commands in this handbook start at the repository root unless
a section says otherwise. Each runbook identifies the database it uses.
