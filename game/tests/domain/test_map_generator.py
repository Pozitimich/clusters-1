import pytest

from domain.errors import InvalidSessionConfig
from domain.map_generator import generate_map
from domain.models import LocationType


def test_generates_requested_count(basic_config):
    m = generate_map(basic_config)
    assert len(m.locations) == basic_config.target_location_count


def test_ratios_roughly_respected(basic_config):
    m = generate_map(basic_config)
    types = [loc.type for loc in m.locations.values()]
    assert types.count(LocationType.STAR) >= 1
    assert types.count(LocationType.ASTEROID_FIELD) >= 1
    assert types.count(LocationType.CRYSTAL_FIELD) >= 1


def test_invalid_ratios_rejected(basic_config):
    bad = basic_config.__class__(
        session_id="s",
        map_width=20,
        map_height=20,
        target_location_count=10,
        star_ratio=0.6,
        asteroid_ratio=0.6,
        crystal_ratio=0.0,
        min_distance=1.0,
        seed=1,
    )
    with pytest.raises(InvalidSessionConfig):
        generate_map(bad)


def test_ids_unique_and_prefixed(basic_config):
    m = generate_map(basic_config)
    ids = list(m.locations.keys())
    assert len(ids) == len(set(ids))
    for lid in ids:
        assert lid.startswith(("star_", "ast_", "cry_"))
