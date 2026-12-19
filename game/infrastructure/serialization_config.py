from __future__ import annotations

from domain.game_rules import SessionConfig


def config_to_dict(c: SessionConfig) -> dict:
    return {
        "session_id": c.session_id,
        "map_width": c.map_width,
        "map_height": c.map_height,
        "target_location_count": c.target_location_count,
        "location_ratios": dict(c.location_ratios),
        "min_distance": c.min_distance,
        "seed": c.seed,
        "session_turns": c.session_turns,
        "spawn_mode": c.spawn_mode,
    }


def config_from_dict(d: dict) -> SessionConfig:
    return SessionConfig(
        session_id=d["session_id"],
        map_width=d["map_width"],
        map_height=d["map_height"],
        target_location_count=d["target_location_count"],
        location_ratios=dict(d.get("location_ratios", {})),
        min_distance=d["min_distance"],
        seed=d.get("seed"),
        session_turns=d.get("session_turns"),
        spawn_mode=d.get("spawn_mode", "free"),
    )
