# Cooking George — xLift issue to draft PR

## Automatic path

Apply **factory-ready** as dougkang to an open frontend issue after writing the reproduction and expected behavior. GitHub Actions prepares an immutable brief. The Mac checks the last 100 successful issue workflow runs every two minutes while logged in and awake. It processes one job at a time, oldest first. Artifacts expire after seven days.

Cooking George checks the main commit, issue contents, timestamp and most recent owner label. It sends tracked frontend source and small fixtures to a short-lived Codex CLI session with shell, plugins, hooks, connected apps and web search disabled. The model returns JSON file contents. The worker permits up to ten files and 150 KB across frontend source and new regression tests. Existing tests, API contracts, workflow changes, dependencies, backend code and deletions are out of scope.

The worker publishes a new branch and **draft** PR. GitHub runs the factory tests, frontend suite, build and Chrome checks on the PR. A draft can have failing checks. Nothing merges automatically. Review generated tests and changes before merging.

## Install once on macOS

Use a trusted checkout with Python 3.9+, Git, a logged-in Codex CLI (or ChatGPT desktop app), and GitHub CLI login or a working macOS Git HTTPS credential for github.com. GitHub access must allow reading Actions artifacts and writing repository contents, labels and pull requests. Credentials stay out of the plist and the model prompt. No public listener or self-hosted Actions runner is needed.

```sh
python3 factory/install.py
```

The installer checks Codex login and GitHub access, creates the label if absent, and installs a per-user LaunchAgent. It copies the worker into Application Support. Reinstall to update the snapshot when idle. If GitHub authentication is missing, use `gh auth login --hostname github.com` in Terminal, then repeat setup.

```sh
launchctl print "gui/$(id -u)/com.dougkang.xlift-factory"
cd "$HOME/Library/Application Support/xLiftFactory"
cat jobs.json
tail -n 30 worker.log errors.log
```

Removing the label, closing the issue or changing the brief or main invalidates pending work at the next check. Cancellation does not delete a branch already pushed. Transient failures get one retry. Run IDs are journaled across restarts, and branch names are deterministic. Close any previous draft and remove/reapply the label to request a fresh job. To stop polling, run `python3 factory/install.py --remove` from the checkout. Job history stays on the Mac.

## Manual fallback

1. Stop automatic polling before using the manual path. As dougkang, apply it to an open frontend issue with a reproduction and acceptance criteria. A successful **xLift factory / prepare** run produces a seven-day artifact named `factory-<number>`. Unzip its job.json outside the checkout.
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
