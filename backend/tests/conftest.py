import socket

import pytest


@pytest.fixture(autouse=True)
def _block_network(request, monkeypatch):
    """Tests never touch the network unless marked `live`."""
    if request.node.get_closest_marker("live"):
        return

    def guard(*args, **kwargs):
        raise RuntimeError("network disabled in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)


@pytest.fixture
def engine(tmp_path):
    from ffmodel.contract.db import get_engine
    from ffmodel.contract.migrate import migrate

    eng = get_engine(f"sqlite:///{tmp_path}/t.sqlite")
    migrate(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def fixture_engine(engine):
    from tests.fixtures.dataset import load_fixture

    with engine.begin() as conn:
        load_fixture(conn)
    return engine


@pytest.fixture
def impact_engine(engine):
    from tests.fixtures.impact_dataset import load_impact_fixture

    with engine.begin() as conn:
        load_impact_fixture(conn)
    return engine


@pytest.fixture
def historical_dab(monkeypatch):
    """Replay the pre-009/010 snapshots with the model they recorded, before 7442358."""
    from ffmodel.core.model import availability
    from ffmodel.tools.impact_analysis import cache

    cache.clear()
    monkeypatch.setattr(availability, "ABAR", 0.770113)
    monkeypatch.setattr(availability, "B1", 0.586418)
    monkeypatch.setattr(availability, "B2", 0.144796)
    monkeypatch.setattr(availability, "B3", 0.0)
    yield
    cache.clear()
