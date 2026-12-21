import pytest
from sqlalchemy import text

from ffmodel.adapters.common import data_transaction, finish_run, start_run
from ffmodel.core import cache
from ffmodel.core.scoring import get_format
from ffmodel.tools.impact_analysis import cache as impact
from ffmodel.tools.impact_analysis.settings import AnalysisSettings
from tests.fixtures import dataset as fx


def test_cached_results_follow_committed_batches(fixture_engine):
    engine = fixture_engine
    settings = AnalysisSettings(1, 1, as_of=fx.FIXTURE_TODAY)
    fmt = get_format("9cat_h2h")
    ids = [fx.DONCIC]

    def read():
        with engine.connect() as conn:
            proj = cache.projections(conn, ids, fmt, settings)[fx.DONCIC]
            rate = cache.dab(conn, ids, settings.as_of)[fx.DONCIC]
            spread = cache.spread(conn, fmt, settings, lambda: proj.games_found)
            original = impact.original(conn, settings, lambda: proj.games_found)
            computed = impact.computed(conn, settings, [], lambda: proj.games_found)
            return proj.games_found, rate, spread, original, computed

    run = start_run(engine, "nba_stats", {})
    before = read()
    assert before[0] == 74
    for game, expected in [(9, 73), (7, 72)]:
        with data_transaction(engine) as conn:
            conn.execute(
                text("DELETE FROM player_game WHERE player_id=:p AND game_id=:g"),
                {"p": fx.DONCIC, "g": fx.G[game][0]},
            )
            assert read() == before
        warm = read()
        assert warm == (expected, warm[1], expected, expected, expected)
        assert warm[1] != before[1]
        impact.clear()
        assert read() == warm
        before = warm
    finish_run(engine, run, "succeeded")
    assert read() == before


def test_failed_batch_preserves_revision(fixture_engine):
    with fixture_engine.connect() as reader:
        revision = cache._data_revision(reader)
        with pytest.raises(RuntimeError):
            with data_transaction(fixture_engine):
                raise RuntimeError("abort batch")
        assert cache._data_revision(reader) == revision
