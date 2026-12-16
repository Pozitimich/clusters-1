# domain/map_generator.py
from __future__ import annotations

import random

from domain.errors import InvalidSessionConfig, MapGenerationError
from domain.game_rules import SessionConfig
from domain.models import (
    AsteroidField,
    CrystalField,
    GameMap,
    Location,
    LocationType,
    Star,
)
from domain.poisson_disk import Point, generate_poisson_points

# Допуск на сумму долей типов локаций
_RATIO_TOLERANCE = 1e-6


def validate_config(config: SessionConfig) -> None:
    if config.map_width <= 0 or config.map_height <= 0:
        raise InvalidSessionConfig("map dimensions must be positive")
    if config.target_location_count <= 0:
        raise InvalidSessionConfig("target_location_count must be positive")
    if config.min_distance <= 0:
        raise InvalidSessionConfig("min_distance must be positive")
    total_ratio = config.star_ratio + config.asteroid_ratio + config.crystal_ratio
    if abs(total_ratio - 1.0) > _RATIO_TOLERANCE:
        raise InvalidSessionConfig(
            f"ratios must sum to 1.0, got {total_ratio}"
        )
    if config.star_ratio < 0 or config.asteroid_ratio < 0 or config.crystal_ratio < 0:
        raise InvalidSessionConfig("ratios must be non-negative")


def _assign_types(
    count: int,
    star_ratio: float,
    asteroid_ratio: float,
    crystal_ratio: float,
    rng: random.Random,
) -> list[LocationType]:
    """
    Разбить count локаций на типы по долям с максимально точным округлением.
    """
    raw = [
        (LocationType.STAR, count * star_ratio),
        (LocationType.ASTEROID_FIELD, count * asteroid_ratio),
        (LocationType.CRYSTAL_FIELD, count * crystal_ratio),
    ]
    floors = [(t, int(v)) for t, v in raw]
    remainder = count - sum(v for _, v in floors)

    # Распределяем остаток по наибольшим дробным частям
    fractions = sorted(
        ((t, v - int(v)) for t, v in raw),
        key=lambda kv: kv[1],
        reverse=True,
    )
    extra = {t: 0 for t, _ in floors}
    for i in range(remainder):
        extra[fractions[i % len(fractions)][0]] += 1

    types: list[LocationType] = []
    for t, base in floors:
        types.extend([t] * (base + extra[t]))

    rng.shuffle(types)
    return types


def generate_map(config: SessionConfig) -> GameMap:
    """
    Сгенерировать карту по параметрам сессии.

    Точки берутся из Poisson disk sampling; если точек больше, чем
    target_location_count, случайно отбираем нужное количество.
    Если меньше — берём сколько есть.
    """
    validate_config(config)

    rng = random.Random(config.seed)

    points: list[Point] = generate_poisson_points(
        width=config.map_width,
        height=config.map_height,
        min_distance=config.min_distance,
        seed=config.seed,
    )

    if len(points) < config.target_location_count:
        # Не удалось набрать нужное количество — берём сколько есть
        selected = points
    else:
        selected = rng.sample(points, config.target_location_count)
        
    selected_set = {(p.x, p.y) for p in selected}
    leftover = [p for p in points if (p.x, p.y) not in selected_set]
    reserve: list[Location] = []
    for i, p in enumerate(leftover, start=1):
        reserve.append(Star(id=f"reserve_{i:03d}", x=p.x, y=p.y))

    types = _assign_types(
        len(selected),
        config.star_ratio,
        config.asteroid_ratio,
        config.crystal_ratio,
        rng,
    )

    counters = {
        LocationType.STAR: 0,
        LocationType.ASTEROID_FIELD: 0,
        LocationType.CRYSTAL_FIELD: 0,
    }
    prefix = {
        LocationType.STAR: "star",
        LocationType.ASTEROID_FIELD: "ast",
        LocationType.CRYSTAL_FIELD: "cry",
    }

    locations = {}
    for point, loc_type in zip(selected, types):
        counters[loc_type] += 1
        loc_id = f"{prefix[loc_type]}_{counters[loc_type]:03d}"
        if loc_type is LocationType.STAR:
            loc = Star(id=loc_id, x=point.x, y=point.y)
        elif loc_type is LocationType.ASTEROID_FIELD:
            loc = AsteroidField(id=loc_id, x=point.x, y=point.y)
        else:
            loc = CrystalField(id=loc_id, x=point.x, y=point.y)
        locations[loc_id] = loc

    return GameMap(
        width=config.map_width,
        height=config.map_height,
        locations=locations,
        reserve_locations=reserve,
    )