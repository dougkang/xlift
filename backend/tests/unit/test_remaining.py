from datetime import date

import pytest

from ffmodel.tools.impact_analysis.settings import AnalysisSettings


@pytest.mark.parametrize("snapshot, first", [(13, 16), (18, 19), (22, 23)])
def test_remaining_stays_inside_matchup(snapshot, first):
    settings = AnalysisSettings(
        1,
        1,
        mode="tactical",
        period_start=date(2026, 11, 16),
        period_end=date(2026, 11, 22),
        matchup_as_of=date(2026, 11, snapshot),
    )
    # A start after the end represents an empty remaining schedule.
    assert settings.remaining == (date(2026, 11, first), date(2026, 11, 22))


def test_missing_matchup_has_no_remaining_window():
    assert AnalysisSettings(1, 1, mode="tactical").remaining is None
