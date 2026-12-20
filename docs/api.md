[Handbook](README.md) / HTTP API

# Reproduce an analysis

The default server listens on `http://127.0.0.1:8000`. See [interactive docs](http://127.0.0.1:8000/docs)
and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) on a running server. The
[route definitions](../backend/src/ffmodel/api/routes.py) and [schemas](../backend/src/ffmodel/api/schemas.py)
describe the checked-out version.

| Method | Path | Use |
| --- | --- | --- |
| GET | `/api/health` | Check process and schema version. A healthy empty database also passes. |
| GET | `/api/leagues` | Find numeric league IDs and scoring formats. |
| GET | `/api/leagues/{league_id}` | Find team IDs, data freshness and the current matchup. |
| POST | `/api/impact/analyze` | Simulate the full scenario and compare with the original. |
| POST | `/api/impact/players` | Search players and inspect eligibility after the same moves. |
| POST | `/api/player-analysis/leaderboard` | Rank a pool for one team or the league. |
| POST | `/api/player-analysis/trades` | Find balanced one-for-one trades using imported rosters. |

## Fixture smoke test

Start [the fixture server](runbooks/local.md) first. Run this from another terminal.
It checks every API route, including both modes, using only the Python standard library.
For a real league, discover IDs and choose an appropriate analysis date first.

```bash
python3 - <<'PY'
import json
from urllib.request import Request, urlopen

def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request("http://127.0.0.1:8000/api/" + path, data=data,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=60) as response:
        print(response.status, path, (body or {}).get("mode", ""))
        return json.load(response)

assert call("health")["status"] == "ok"
assert any(item["league_id"] == 1 for item in call("leagues"))
league = call("leagues/1")
assert len(league["teams"]) == 4 and league["current_matchup"]
base = {"league_id": 1, "team_id": 1, "as_of": "2026-11-18"}
for mode in ("strategic", "tactical"):
    result = call("impact/analyze", dict(base, mode=mode, iterations=1000))
    assert result["settings"]["mode"] == mode and result["rosters"]
assert "players" in call("impact/players", base)
assert "entries" in call("player-analysis/leaderboard", dict(base, min_games=1))
assert len(call("player-analysis/trades", base)["rows"]) == 3
PY
```

Expect eight HTTP 200 responses and no assertion failures. Each trade row represents one
other team, even when its suggested trade is null.

## Replay a move

This fixture request drops Alpha One. Copy the complete `moves` array into a subsequent
picker request to inspect the resulting free slot. Omitting it restores the imported baseline.

```bash
curl -fsS http://127.0.0.1:8000/api/impact/analyze \
  -H 'Content-Type: application/json' \
  -d '{"league_id":1,"team_id":1,"as_of":"2026-11-18","iterations":1000,
       "moves":[{"type":"drop","team_id":1,"player_id":1}]}' \
  | python3 -c 'import json,sys; print("Changes present", bool(json.load(sys.stdin)["changes"]))'
```

### Inputs worth recording

- Impact defaults to strategic mode, 82 games, `dab_tag`, 25,000 iterations and seed 20261023.
  Valid windows are 1–82 and iterations 1,000–50,000. Use the same seed, date, database
  snapshot and settings for before/after comparisons.
- Tactical derives period and opponent from the imported matchup. Strategic focus accepts
  another team's `focus_opponent_id`. Use `as_of` to pin history, never as a roster time machine.
- The leaderboard defaults to free agents, a minimum of five games and top 25. Its `pool`
  accepts `"free_agents"`, `"all"` or a numeric team ID. Player Analysis ignores Impact moves.

For HTTP 404 verify the league and team pairing. For 422 read the response `detail`.
A move error includes a code, message and zero-based `move_index`. A negative index means
no specific edit was identified. Schema errors can instead list invalid fields. Inspect
`warnings` even for successful responses. See [troubleshooting](runbooks/troubleshooting.md).
