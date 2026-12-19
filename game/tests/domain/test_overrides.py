from __future__ import annotations

from domain import stats as _stats


def test_resolve_no_overrides():
    st = _stats.resolve_unit_stats("scout")
    assert st["power"] == 2
    assert "movable" in st["tags"]
    assert "can_fight" in st["tags"]


def test_all_players_override():
    overrides = {"all_players": {"units": {"scout": {"power": 5}}}}
    st = _stats.resolve_unit_stats("scout", overrides=overrides)
    assert st["power"] == 5
    assert st["range"] == 3.0


def test_player_override_beats_all_players():
    overrides = {
        "all_players": {"units": {"scout": {"power": 5}}},
        "players": {"bob": {"units": {"scout": {"power": 7}}}},
    }
    st = _stats.resolve_unit_stats("scout", login="bob", overrides=overrides)
    assert st["power"] == 7
    st2 = _stats.resolve_unit_stats("scout", login="alice", overrides=overrides)
    assert st2["power"] == 5


def test_object_override_beats_player():
    overrides = {
        "players": {"bob": {"units": {"scout": {"power": 7}}}},
        "objects": {"scout_002": {"power": 9}},
    }
    st = _stats.resolve_unit_stats(
        "scout", login="bob", object_id="scout_002", overrides=overrides
    )
    assert st["power"] == 9


def test_default_marker_skips_field():
    overrides = {"players": {"bob": {"units": {"scout": {"power": "@default"}}}}}
    st = _stats.resolve_unit_stats("scout", login="bob", overrides=overrides)
    assert st["power"] == 2


def test_tags_inherit_true_adds():
    overrides = {
        "players": {"bob": {"units": {"scout": {"tags": ["logistics_center"]}}}}
    }
    st = _stats.resolve_unit_stats("scout", login="bob", overrides=overrides)
    assert "logistics_center" in st["tags"]
    assert "movable" in st["tags"]
    assert "can_fight" in st["tags"]


def test_tags_inherit_false_replaces():
    overrides = {
        "players": {
            "bob": {"units": {"scout": {"tags": ["only"], "inherit_tags": False}}}
        }
    }
    st = _stats.resolve_unit_stats("scout", login="bob", overrides=overrides)
    assert st["tags"] == ["only"]
def test_inherit_tags_not_in_effective_stats():
    st = _stats.resolve_unit_stats("scout")
    assert "inherit_tags" not in st
    overrides = {"players": {"bob": {"units": {"scout": {"power": 5}}}}}
    st2 = _stats.resolve_unit_stats("scout", login="bob", overrides=overrides)
    assert "inherit_tags" not in st2
