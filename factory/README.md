# xLift frontend pilot

The pilot takes one owner-approved issue to a reviewable patch. GitHub Actions prepares a job and checks pull requests. A person starts the local worker and reviews its output before executing tests. No production database, Yahoo session, deployment or automatic push is required.

## Run a job

1. After the workflow lands on main, create the GitHub label `factory-ready` once. As dougkang, apply it to an open frontend issue with a reproduction and acceptance criteria. A successful **xLift factory / prepare** run produces a seven-day artifact named `factory-<number>`. Unzip its job.json outside the checkout.
2. From a clean xLift checkout on that same main commit, run the commands below. Use Python 3.9+, Git, Node 22 and an authenticated Codex CLI on PATH or the bundled macOS CLI. The worker needs GitHub public API and Codex connectivity. Run on a low-privilege account without production secrets. A temporary clone separates files but is not a security boundary.

```sh
python3 factory/pilot.py work ~/Downloads/job.json
# Inspect the printed patch path, including all test changes.
patch_path=.factory/REPLACE_WITH_JOB_ID/change.patch
cat "$patch_path"
# Only replay after review. This executes the supplied frontend code.
python3 factory/pilot.py replay "$patch_path"
```

3. Replay applies a reviewed diff in disposable clones, checks scope, installs locked dependencies and runs Vitest and the production build. For offline replay append `--modules frontend/node_modules` with a matching local install. Apply the patch on a separate branch with `git apply "$patch_path"` and open a draft PR. PR checks repeat the suite and run the actual browser measurement at 390 and 1280 CSS pixels. Review the results before merging.

The local worker rechecks the owner label, issue contents, update timestamp and main SHA before work and before returning a patch. Removing the label invalidates the result at the next check. An edit, new main commit or failed attempt calls for removing and reapplying the label. Atomic claim directories in .factory prevent duplicate work per checkout. For issues with 100 or more events, review manually. There is no background polling or automatic retry.

## First case — #35

Plot rounded the step between stacked bars while labels used fixed 18 px rows. The 23-player fixture had an 11 px error. Keep half an inner gap at each outer edge and disable step rounding. The Vitest case checks segment and tick positions for 1, 10, 23 and 150 players, including reordered rows and negative values. The browser check uses rendered label and bar centers with a 2 px tolerance. No projections or category scoring change.

Run `python3 -m unittest discover -s factory` for intake and scope checks. From frontend, run `npm test -- tests/leaderboard-alignment.test.tsx` or `node checks/browser.mjs` with CHROME set to the browser executable if google-chrome is not on PATH.
