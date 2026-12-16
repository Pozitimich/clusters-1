import math

from domain.poisson_disk import generate_poisson_points


def test_min_distance_holds():
    pts = generate_poisson_points(20, 20, 1.0, seed=1)
    assert len(pts) > 0
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            assert math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y) >= 1.0 - 1e-9


def test_deterministic_with_seed():
    a = generate_poisson_points(20, 20, 1.0, seed=7)
    b = generate_poisson_points(20, 20, 1.0, seed=7)
    assert [(p.x, p.y) for p in a] == [(p.x, p.y) for p in b]
