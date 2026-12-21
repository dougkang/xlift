"""Compare results with pre-010 fixtures: drop later additions when they're at their default
values (null, or `standings: "matchup"`), so anything else still differs."""

# Keys added since (010, and 011's focus), by where they appear; each must be null by default.
ADDED = {"expected_record", "expected", "expected_wins", "win_pct", "focus", "focus_opponent_id"}


def strip_010(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in ADDED and v is None:
                continue
            if k == "standings" and v == "matchup":
                continue
            out[k] = strip_010(v)
        return out
    if isinstance(obj, list):
        return [strip_010(v) for v in obj]
    return obj


def assert_snapshot(actual, expected, path):
    """Keep structure, ordering and discrete fields exact. Allow only floating-point noise."""
    import math

    assert type(actual) is type(expected), f"{path}: {type(actual)} != {type(expected)}"
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys(), path
        for key, value in expected.items():
            assert_snapshot(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        assert len(actual) == len(expected), path
        for index, value in enumerate(expected):
            assert_snapshot(actual[index], value, f"{path}[{index}]")
    elif isinstance(expected, float):
        # NumPy's vectorized math can differ in the last few bits across platforms.
        assert math.isclose(actual, expected, abs_tol=1e-12, rel_tol=1e-12), (
            f"{path}: {actual} != {expected}"
        )
    else:
        assert actual == expected, path
