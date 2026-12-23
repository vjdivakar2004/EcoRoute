"""
Model-level tests (no database, no OR-Tools needed).

Run from the project root:   python -m pytest tests -q
"""
import itertools
import random

import pandas as pd

from routing.baseline import nearest_neighbour_route, route_distance
from routing.comparison import compare_vehicles, baseline_comparison
from sustainability.costs import DEFAULT_PARAMETERS, operating_cost
from sustainability.emissions import (
    vehicle_emissions,
    load_adjusted_distance
)


def random_instance(n, seed):
    rng = random.Random(seed)
    pts = [(rng.random() * 20, rng.random() * 20) for _ in range(n)]
    m = [[((a[0]-b[0])**2 + (a[1]-b[1])**2) ** 0.5 for b in pts] for a in pts]
    w = [0.0] + [rng.choice([1, 2, 5, 40, 80]) for _ in range(n - 1)]
    return m, w


def all_routes(n, depot=0):
    others = [i for i in range(n) if i != depot]
    for perm in itertools.permutations(others):
        yield [depot, *perm, depot]


def objective_value(route, m, w, cap, k, lam):
    plain = route_distance(route, m)
    adjusted = load_adjusted_distance(route, m, w, cap, k)
    return plain + lam * (adjusted - plain)


# ---------------------------------------------------------------- emissions
def test_ev_grid_emissions():
    r = vehicle_emissions(100, "ELECTRIC", 1, 2.31,
                          ev_kwh_per_km=0.2, grid_co2_kg_per_kwh=0.7)
    assert abs(r["energy_consumption"] - 20) < 1e-9
    assert abs(r["co2_kg"] - 14) < 1e-9
    assert r["tailpipe_co2_kg"] == 0.0 and r["fuel_litres"] == 0.0


def test_ev_old_behaviour_kept_without_grid_factor():
    r = vehicle_emissions(100, "ELECTRIC", 1, 2.31)
    assert r["co2_kg"] == 0.0 and r["energy_consumption"] is None


def test_operating_cost():
    p = DEFAULT_PARAMETERS
    assert abs(operating_cost("PETROL", 10, 0, p) - 10 * p["petrol_price_per_litre"]) < 1e-9
    assert abs(operating_cost("DIESEL", 10, 0, p) - 10 * p["diesel_price_per_litre"]) < 1e-9
    assert abs(operating_cost("ELECTRIC", 0, 10, p) - 10 * p["electricity_price_per_kwh"]) < 1e-9


# --------------------------------------------------------------- load model
def test_load_model_equals_distance_when_factor_zero():
    m, w = random_instance(6, 1)
    route = [0, 3, 1, 5, 2, 4, 0]
    assert abs(load_adjusted_distance(route, m, w, 100, 0)
               - route_distance(route, m)) < 1e-9


def test_load_model_matches_weight_times_distance_identity():
    """
    sum(leg x load) == sum(weight_j x distance travelled before delivering j)
    -- this identity is what the OR-Tools objective relies on.
    """
    m, w = random_instance(7, 3)
    cap, k = 120.0, 0.25
    route = [0, 4, 2, 6, 1, 5, 3, 0]

    plain = route_distance(route, m)
    adjusted = load_adjusted_distance(route, m, w, cap, k)

    cumulative, total = 0.0, 0.0
    for a, b in zip(route[:-1], route[1:]):
        cumulative += m[a][b]
        if b != 0:
            total += w[b] * cumulative

    assert abs((adjusted - plain) - k / cap * total) < 1e-9


def test_co2_objective_can_choose_a_different_route_than_distance():
    """
    Brute-force check that the load-aware model is a genuinely different
    objective: for some instances the lowest-emission route is not the
    shortest route and has lower load-aware consumption.
    """
    cap, k = 100.0, 0.5
    found = 0

    for seed in range(30):
        m, w = random_instance(7, seed)
        shortest = min(all_routes(7), key=lambda r: route_distance(r, m))
        greenest = min(all_routes(7),
                       key=lambda r: objective_value(r, m, w, cap, k, 1.0))
        if route_distance(greenest, m) > route_distance(shortest, m) + 1e-9:
            found += 1
            assert (load_adjusted_distance(greenest, m, w, cap, k)
                    < load_adjusted_distance(shortest, m, w, cap, k))

    assert found > 0


# ---------------------------------------------------------------- baselines
def test_nearest_neighbour_is_valid_route():
    m, _ = random_instance(8, 5)
    r = nearest_neighbour_route(m, 2)
    assert r[0] == r[-1] == 2
    assert sorted(r[:-1]) == list(range(8))


# ------------------------------------------------------ comparison engine
def _vehicles():
    return [
        {"id": 1, "vehicle_code": "PET", "vehicle_type": "Van",
         "fuel_type": "PETROL", "fuel_efficiency_km_per_l": 12,
         "capacity_kg": 500, "max_range_km": 500},
        {"id": 2, "vehicle_code": "DSL", "vehicle_type": "Truck",
         "fuel_type": "DIESEL", "fuel_efficiency_km_per_l": 10,
         "capacity_kg": 800, "max_range_km": 500},
        {"id": 3, "vehicle_code": "EV", "vehicle_type": "E-Van",
         "fuel_type": "ELECTRIC", "fuel_efficiency_km_per_l": 1,
         "capacity_kg": 600, "max_range_km": 500},
        {"id": 4, "vehicle_code": "SMALL", "vehicle_type": "Bike",
         "fuel_type": "PETROL", "fuel_efficiency_km_per_l": 40,
         "capacity_kg": 50, "max_range_km": 500},
        {"id": 5, "vehicle_code": "SHORT", "vehicle_type": "E-Scooter",
         "fuel_type": "ELECTRIC", "fuel_efficiency_km_per_l": 1,
         "capacity_kg": 600, "max_range_km": 1},
    ]


def _fake_optimizer(matrix, depot=0, max_range_km=None, **kwargs):
    route = nearest_neighbour_route(matrix, depot)
    if max_range_km is not None and route_distance(route, matrix) > max_range_km:
        raise RuntimeError("No feasible route found for the selected vehicle.")
    return route


def _dataset(n=8):
    m, _ = random_instance(n, 11)
    df = pd.DataFrame({
        "latitude": [0.0] * n, "longitude": [0.0] * n,
        "package_weight": [0.0] + [50.0] * (n - 1)   # 350 kg total
    })
    return df, m


def test_vehicle_comparison_feasibility_and_recommendation():
    df, m = _dataset()
    p = dict(DEFAULT_PARAMETERS)

    result = compare_vehicles(df, 0, _vehicles(), p, objective="DISTANCE",
                              criterion="CO2", matrix=m,
                              optimizer=_fake_optimizer)

    rows = {r["vehicle_code"]: r for r in result["rows"]}

    assert rows["SMALL"]["feasible"] is False and "Capacity" in rows["SMALL"]["reason"]
    assert rows["SHORT"]["feasible"] is False and "range" in rows["SHORT"]["reason"].lower()
    assert all(rows[c]["feasible"] for c in ("PET", "DSL", "EV"))

    feasible = [r for r in result["rows"] if r["feasible"]]
    assert result["recommended"] is min(feasible, key=lambda r: r["co2_kg"])
    assert result["recommended"]["vehicle_code"] in result["explanation"]


def test_recommendation_changes_with_criterion():
    df, m = _dataset()
    p = dict(DEFAULT_PARAMETERS)
    p["electricity_price_per_kwh"] = 100.0     # make EV expensive to run

    by_cost = compare_vehicles(df, 0, _vehicles(), p, criterion="COST",
                               matrix=m, optimizer=_fake_optimizer)
    by_co2 = compare_vehicles(df, 0, _vehicles(), p, criterion="CO2",
                              matrix=m, optimizer=_fake_optimizer)

    assert by_cost["recommended"]["vehicle_code"] != "EV"
    assert by_co2["recommended"]["vehicle_code"] == "EV"
    assert any("Trade-off" in n for n in by_cost["notes"])


def test_no_feasible_vehicle():
    df, m = _dataset()
    result = compare_vehicles(df, 0, [_vehicles()[3]], dict(DEFAULT_PARAMETERS),
                              matrix=m, optimizer=_fake_optimizer)
    assert result["recommended"] is None and "No available vehicle" in result["explanation"]


def test_baseline_comparison_table():
    m, w = random_instance(7, 2)
    base = list(range(7)) + [0]
    nn = nearest_neighbour_route(m, 0)
    table = baseline_comparison(
        {"Dataset order": base, "Nearest neighbour": nn, "OR-Tools optimized": nn},
        m, w, 500, "DIESEL", 10, dict(DEFAULT_PARAMETERS))
    assert list(table["Method"]) == ["Dataset order", "Nearest neighbour", "OR-Tools optimized"]
    assert abs(table.iloc[1]["OR-Tools improvement: distance (%)"]) < 1e-9
