# How accurate was tactical mode in CCSV?

**Tactical picked 54 of 72 in-week winners (75%) and 506 of 640 decided categories
(79.1%).** The average miss was **0.64 category wins** out of nine. The 72 predictions
cover just **18 different matchups** in Weeks 2 and 3 of 2026–27. Six of the eight
capture dates came from Week 2.

The most useful result was a better estimate of the **final category record**. Simply
keeping the current score missed by 0.98 categories on average. For picking winners,
the current leader was almost as good as tactical, with 53.5 correct calls after giving
half credit for three tied scoreboards. An early lead is already a strong signal.

**Be cautious before games start.** In a separate replay of 45 reconstructed openers,
only 7 of 15 favorites with at least 80% confidence won. In-week, 33 of 35 such
favorites won. The samples cover different weeks. Neither rate is a guarantee.

[Forecast CSV](../analysis/tactical_ccsv.csv) · [Replay](../analysis/tactical_backtest.py) ·
[Scoring](../analysis/tactical_metrics.py) · [Interactive notebook](../analysis/tactical_calibration_analysis.py)

## What the model added during the week

Each row uses the same 72 forecasts. Lower is better for the Brier score and the mean
absolute error (MAE). Ties count half in expected category wins and probability scoring.

| Method | Winner accuracy | Matchup Brier | Category accuracy | Category Brier | Wins MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tactical | 75.0% | .147 | 79.1% | .136 | .64 |
| Current leader | 74.3% | .247 | 76.8% | .220 | .98 |
| Strategic, frozen at opening | 58.3% | .231 | 60.0% | .237 | 1.25 |
| Strategic, rerun at cutoff | 79.2% | .170 | 71.2% | .190 | .89 |
| Coin flip | 50.0% | .250 | 50.0% | .247 | 1.28 |
| Tactical with availability experiment | 80.6% | .134 | 78.3% | .141 | .71 |

The rerun strategic favorite won three more matchups than tactical. Its probabilities
were less accurate on average. Strategic reruns use the same day's roster and history,
but simulate a typical full week without the scoreboard. For the leader baseline we
assign 100% to the current winner, 0% to the loser and 50% to ties. This makes it a
demanding comparison for accuracy and a weak one for probability calibration. Projecting
both teams' cumulative counting totals at the same elapsed-time pace leaves order and
shooting ratios unchanged, so it gives the same picks.

When the live lead was at most one category, tactical picked **12/20** winners.
With a wider margin it picked **42/52**. On October 30, t.11 and t.12 were tied
4–4–1, with 28 threes apiece. Tactical gave t.11 an 89.1% outright chance to win
and an 84.2% chance to win threes. It lost threes 32–35 and points 338–339,
finishing 4–5. A single category could have flipped the matchup.

### By evening cutoff

The cutoff includes that day's games. Every row has nine pairings and 80 decided
categories. The same tied category in each week's final is excluded on every replay.

| Week | Cutoff | Days left | Winners | Leader credit | Matchup Brier | Category accuracy | Wins MAE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | Oct 26 | 6 | 6/9 | 5 | .191 | 75.0% | .80 |
| 2 | Oct 27 | 5 | 7/9 | 6 | .146 | 76.3% | .58 |
| 2 | Oct 28 | 4 | 6/9 | 6 | .164 | 81.3% | .61 |
| 2 | Oct 29 | 3 | 6/9 | 7 | .194 | 81.3% | .61 |
| 2 | Oct 30 | 2 | 7/9 | 7 | .151 | 86.3% | .52 |
| 2 | Oct 31 | 1 | 7/9 | 6.5 | .135 | 93.8% | .69 |
| 3 | Nov 2 | 6 | 8/9 | 8 | .100 | 68.8% | .66 |
| 3 | Nov 3 | 5 | 7/9 | 8 | .097 | 70.0% | .65 |

No NBA games took place November 3. The second Week 3 forecast has updated rosters
but the same scoreboard. Only Week 2 covers the last four days. There is too little
evidence for a general day-by-day accuracy curve.

### Category forecasts and calibration

| Category | Correct / decided | Accuracy | Brier |
| --- | ---: | ---: | ---: |
| FT% | 63/72 | 87.5% | .090 |
| Threes | 62/72 | 86.1% | .089 |
| Assists | 61/72 | 84.7% | .132 |
| Rebounds | 61/72 | 84.7% | .135 |
| Points | 60/72 | 83.3% | .111 |
| Blocks | 57/72 | 79.2% | .120 |
| Steals | 46/66 | 69.7% | .143 |
| FG% | 49/72 | 68.1% | .211 |
| Turnovers | 47/70 | 67.1% | .194 |

| Favorite confidence | In-week calls | Mean confidence | Observed wins |
| --- | ---: | ---: | ---: |
| 50 to <60% | 14 | 54.5% | 6/14 |
| 60 to <70% | 12 | 65.8% | 7/12 |
| 70 to <80% | 11 | 76.3% | 8/11 |
| 80 to <90% | 15 | 86.4% | 14/15 |
| 90 to 100% | 20 | 96.7% | 19/20 |

## Before the week began

We paired Sunday's captured roster with the upcoming opponent and zero starting
totals for Weeks 2–6. These are reconstructed starts. No report from the following
week supplied player performance, roster moves or injury tags. Week 1 lacks a prior
roster. One Week 4 matchup finished tied.

| Forecast | Correct / decided | Matchup Brier | Category accuracy | Wins MAE |
| --- | ---: | ---: | ---: | ---: |
| Tactical | 26/44 | .281 | 64.5% | 1.33 |
| Strategic | 25/44 | .254 | 62.7% | 1.25 |
| Coin flip | 22/44 | .244 | 50.0% | 1.24 |
| Tactical with availability experiment | 31/44 | .227 | 67.3% | 1.18 |

Week 5 was particularly costly (3/9, Brier .413). The archived November 22 export
reports 369 points for t.03 while its makes imply 367. The later November 30
capture contains a corrected Week 5 section alongside Week 6. We selected the
entire corrected Week 5 as labels and verified category counts for both teams.
Excluding Week 5 gives 23/35 and .248 for tactical. No in-week result uses Week 5.

## Should tactical discount missed games?

The production sampler gives each active player every scheduled game left. Holding
the captured rosters fixed, the fitted players had 2,504 scheduled appearances across
in-week cutoffs and actually played 2,207. Repeated forecasts count the same future
game more than once. The diagnostic measures NBA participation, not Yahoo lineup usage.
The alternative draws each player's games from a binomial distribution with the same
schedule and xLift's dAB × injury tag probability. It expected about 2,011 appearances,
overshooting the correction. For openers the corresponding counts were 2,988 scheduled,
2,610 played and 2,403 expected by the alternative.

**Keep the production model unchanged for now.** The experiment improved matchup Brier
in Week 2 (.163 to .142) but worsened it in Week 3 (.098 to .109). It also increased
in-week category MAE. Collect daily exports for additional complete weeks, freeze the
candidate before looking at their outcomes, then compare paired category error and
calibration. The current sample cannot validate a tuned discount.

## Measurement and limitations

- We replayed [CCSV captures at b8792ec](https://github.com/dougkang/ccsv-rumble/tree/b8792ec5b2870210fa54931aef2374711af18770/data)
  against [archived finals](https://github.com/dougkang/ccsv-rumble/tree/b8792ec5b2870210fa54931aef2374711af18770/archive/2026-27)
  with [xLift 3e634dc](https://github.com/dougkang/xlift/tree/3e634dc).
  These are retrospective forecasts. No original live probabilities were available.
- Use the latest week in each dated file, including the second section on October 26.
  Apply the local capture cutoff and xLift's Sunday period normalization. Exclude final
  days, never interpolate missing dates, and check one reciprocal pairing per team.
  Cross-check all final category win counts against Yahoo.
- Use 2025–26 and 2026–27 regular-season logs, 82-game fits through the cutoff,
  25,000 draws and seed 20261023. The schedule uses the captured NBA team through Sunday.
  All 2,304 active player-cutoff counts agreed with production stint-based game counts.
  Three player-cutoffs lacked a fit and contributed zero as in production. The NBA
  database was refreshed through December 20, 2026. Subsequent stat corrections, schedule
  revisions and reconstructed team stints may differ from the data visible on the day.
- As a cross-check, we imported each live roster and matchup into a temporary copy
  of the NBA database and called production `analyze` with the same cutoff. All 72
  outright matchup win probabilities matched the replay exactly.
- The CSV records the lower team key's perspective. Score percentages from summed makes
  and attempts, reverse turnovers, and compare categories won against categories lost.
  The CSV stores outright win and tie probabilities. For each target use
  `p = P(win) + 0.5 × P(tie)` and award 1, 0.5 or 0 for win, tie or loss. Brier here
  means mean squared error against that credit. Scoring the literal UI probability of
  outright victory as a binary event for both sides gives .148 in-week and .286 at opening.
  Accuracy omits final draws and awards half for a forecast with no favorite. Wins MAE
  compares summed category credits. No pair is double-counted.
- Descriptive 95% bootstrap ranges resample 10,000 sets of whole week-opponent pairs,
  retaining each pair's dates and categories. In-week tactical Brier ranged from .069
  to .240. The paired difference against the availability experiment ranged from −.026
  to +.051. The category Brier difference against same-day strategic ranged from −.088
  to −.022. Teams recur across weeks and share NBA slates, so even these ranges cannot
  capture all dependence.

## Reproduce

From the xLift repository root, inspect the checked-in probabilities without a database.

```bash
(cd backend && uv sync --frozen)
backend/.venv/bin/python analysis/tactical_metrics.py
backend/.venv/bin/python -m unittest discover -s analysis -p test_tactical_backtest.py
(cd analysis && uv run marimo run tactical_calibration_analysis.py)
```

To rebuild the CSV, use a fresh database to keep internal player IDs and random streams
repeatable. The NBA load requires network access. Point `CCSV` at a checkout of the linked
revision. The replay opens the configured database in query-only mode. Its stderr audit
lists schedule mismatches, missing projections and appearances after each cutoff.

```bash
export CCSV="/absolute/path/to/ccsv-rumble"
export REPLAY_DIR="$(mktemp -d)"
export FFMODEL_DB_URL="sqlite:///$REPLAY_DIR/ffmodel.sqlite"
export OPENBLAS_NUM_THREADS=1
(cd backend && uv run ffm load nba --season 2025-26 --season 2026-27)
backend/.venv/bin/python analysis/tactical_backtest.py "$CCSV" \
  --corrected-final "5=$CCSV/data/matchups/2026-11-30.csv" \
  --out "$REPLAY_DIR/forecasts.csv"
backend/.venv/bin/python analysis/tactical_metrics.py "$REPLAY_DIR/forecasts.csv"
```

The `--corrected-final` option only replaces scoring labels. An uncorrected invalid
archive stops the run. Keep the same input revision when comparing algorithm changes.
