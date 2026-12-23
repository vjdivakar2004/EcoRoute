"""
OR-Tools objective tests. Skipped automatically if OR-Tools is missing.

Run from the project root:   python -m pytest tests/test_objectives.py -q
"""
import pytest

pytest.importorskip("ortools")

from routing.baseline import route_distance
from routing.ortools_optimizer import optimize_route
from tests.test_comparison import random_instance, objective_value


def _valid(route, n, depot=0):
    return route[0] == route[-1] == depot and sorted(route[:-1]) == list(range(n))


def test_distance_objective_returns_valid_route():
    m, w = random_instance(8, 1)
    r = optimize_route(m, 0, w, 1000, 500, time_limit_seconds=2)
    assert _valid(r, 8)


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
@pytest.mark.parametrize("objective,lam", [("CO2", 1.0), ("BALANCED", 0.5)])
def test_load_aware_objective_is_not_worse_than_shortest_route(seed, objective, lam):
    n, cap, k = 9, 300.0, 0.5
    m, w = random_instance(n, seed)

    shortest = optimize_route(m, 0, w, cap, None, objective="DISTANCE",
                              time_limit_seconds=3)
    aware = optimize_route(m, 0, w, cap, None, objective=objective,
                           load_factor=k, balance_weight=0.5,
                           time_limit_seconds=3)

    assert _valid(aware, n)
    assert (objective_value(aware, m, w, cap, k, lam)
            <= objective_value(shortest, m, w, cap, k, lam) + 1e-6)
    # a route cannot be shorter than the shortest one found
    assert route_distance(aware, m) >= route_distance(shortest, m) - 1e-6


def test_range_constraint_still_enforced():
    m, w = random_instance(8, 4)
    with pytest.raises(RuntimeError):
        optimize_route(m, 0, w, 1000, 1.0, objective="CO2",
                       load_factor=0.25, time_limit_seconds=2)
