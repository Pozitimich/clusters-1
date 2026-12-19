from __future__ import annotations

import random

from domain import stats as _stats
from domain.errors import InvalidSessionConfig, MapGenerationError
from domain.game_rules import SessionConfig
from domain.models import GameMap, Location
from domain.poisson_disk import Point, generate_poisson_points

_RATIO_TOLERANCE = 1e-6


def validate_config(config: SessionConfig) -> None:
    if config.map_width <= 0 or config.map_height <= 0:
        raise InvalidSessionConfig("map dimensions must be positive")
    if config.target_location_count <= 0:
        raise InvalidSessionConfig("target_location_count must be positive")
    if config.min_distance <= 0:
        raise InvalidSessionConfig("min_distance must be positive")
    total = sum(config.location_ratios.values())
    if abs(total - 1.0) > _RATIO_TOLERANCE:
        raise InvalidSessionConfig(
            f"location_ratios must sum to 1.0, got {total}"
        )
    if any(v < 0 for v in config.location_ratios.values()):
        raise InvalidSessionConfig("location_ratios must be non-negative")
    known = set(_stats.location_types())
    for name in config.location_ratios:
        if name not in known:
            raise InvalidSessionConfig(f"unknown location type: {name}")


def _assign_types(
    count: int,
    ratios: dict[str, float],
    rng: random.Random,
) -> list[str]:
    raw = [(name, count * ratio) for name, ratio in ratios.items()]
    floors = [(n, int(v)) for n, v in raw]
    remainder = count - sum(v for _, v in floors)
    fractions = sorted(
        ((n, v - int(v)) for n, v in raw),
        key=lambda kv: kv[1],
        reverse=True,
    )
    extra = {n: 0 for n, _ in floors}
    for i in range(remainder):
        extra[fractions[i % len(fractions)][0]] += 1
    types: list[str] = []
    for n, base in floors:
        types.extend([n] * (base + extra[n]))
    rng.shuffle(types)
    return types


def generate_map(config: SessionConfig) -> GameMap:
    from domain.tags import TAG_STAR, has_tag

    validate_config(config)
    rng = random.Random(config.seed)

    points: list[Point] = generate_poisson_points(
        width=config.map_width,
        height=config.map_height,
        min_distance=config.min_distance,
        seed=config.seed,
    )

    if len(points) < config.target_location_count:
        selected = points
    else:
        selected = rng.sample(points, config.target_location_count)

    selected_set = {(p.x, p.y) for p in selected}
    leftover = [p for p in points if (p.x, p.y) not in selected_set]

    defaults_locs = _stats.load_defaults().get("locations", {})
    reserve_type = None
    for name, st in defaults_locs.items():
        if has_tag(st, TAG_STAR):
            reserve_type = name
            break
    if reserve_type is None:
        reserve_type = next(iter(defaults_locs.keys()), "star")

    reserve: list[Location] = []
    for i, p in enumerate(leftover, start=1):
        reserve.append(Location(id=f"reserve_{i:03d}", type=reserve_type, x=p.x, y=p.y))

    types = _assign_types(len(selected), config.location_ratios, rng)

    counters: dict[str, int] = {}
    locations = {}
    for point, loc_type in zip(selected, types):
        counters[loc_type] = counters.get(loc_type, 0) + 1
        loc_stats = defaults_locs.get(loc_type, {})
        pfx = loc_stats.get("id_prefix", loc_type)
        loc_id = f"{pfx}_{counters[loc_type]:03d}"
        locations[loc_id] = Location(id=loc_id, type=loc_type, x=point.x, y=point.y)

    return GameMap(
        width=config.map_width,
        height=config.map_height,
        locations=locations,
        reserve_locations=reserve,
    )
