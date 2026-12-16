# domain/poisson_disk.py
"""
Poisson disk sampling по алгоритму Бридсона.

Работает в прямоугольной области [0, width] x [0, height].
Возвращает список точек (x, y) с гарантией, что расстояние между
любыми двумя точками не меньше min_distance.

Алгоритм:
  - активный список точек, из которых ещё можно расти;
  - для каждой активной точки делаем k попыток поставить новую
    в кольце [min_distance, 2 * min_distance];
  - если попытка удалась — новая точка добавляется в активный список;
  - если ни одна из k попыток не удалась — точка удаляется из активного.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass
class Point:
    x: float
    y: float


def _dist(a: Point, b: Point) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def generate_poisson_points(
    width: float,
    height: float,
    min_distance: float,
    *,
    k: int = 30,
    seed: int | None = None,
    max_points: int | None = None,
) -> list[Point]:
    """
    Сгенерировать точки в прямоугольнике [0, width] x [0, height]
    с минимальным расстоянием min_distance.

    k           — число попыток на одну активную точку.
    seed        — для детерминизма.
    max_points  — жёсткий предел числа точек (если задан).
    """
    if min_distance <= 0:
        raise ValueError("min_distance must be positive")
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")

    rng = random.Random(seed)

    cell_size = min_distance / math.sqrt(2)
    grid_w = math.ceil(width / cell_size)
    grid_h = math.ceil(height / cell_size)
    grid: list[list[Point | None]] = [
        [None] * grid_w for _ in range(grid_h)
    ]

    def grid_coords(p: Point) -> tuple[int, int]:
        return int(p.x / cell_size), int(p.y / cell_size)

    def fits(p: Point) -> bool:
        gx, gy = grid_coords(p)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < grid_w and 0 <= ny < grid_h:
                    other = grid[ny][nx]
                    if other is not None and _dist(p, other) < min_distance:
                        return False
        return True

    def add_point(p: Point) -> None:
        gx, gy = grid_coords(p)
        grid[gy][gx] = p

    first = Point(rng.uniform(0, width), rng.uniform(0, height))
    add_point(first)
    points: list[Point] = [first]
    active: list[Point] = [first]

    while active and (max_points is None or len(points) < max_points):
        idx = rng.randrange(len(active))
        base = active[idx]
        found = False
        for _ in range(k):
            angle = rng.uniform(0, 2 * math.pi)
            radius = rng.uniform(min_distance, 2 * min_distance)
            candidate = Point(
                base.x + radius * math.cos(angle),
                base.y + radius * math.sin(angle),
            )
            if not (0 <= candidate.x <= width and 0 <= candidate.y <= height):
                continue
            if not fits(candidate):
                continue
            add_point(candidate)
            points.append(candidate)
            active.append(candidate)
            found = True
            break
        if not found:
            active.pop(idx)

    return points