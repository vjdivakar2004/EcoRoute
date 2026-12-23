"""
Vehicle comparison engine and fair-baseline comparison.

compare_vehicles()
    Evaluates every available vehicle for one delivery dataset:
    feasibility (capacity, range) -> route -> CO2 / energy / cost
    -> recommendation for the chosen criterion, with an explanation
    and the trade-offs. Infeasible vehicles are listed with a reason.

baseline_comparison()
    Compares dataset-order routing and nearest-neighbour routing with
    the OR-Tools route for one vehicle.
"""

import pandas as pd

from routing.geospatial import build_distance_matrix
from routing.baseline import route_distance
from analytics.metrics import route_footprint
from sustainability.costs import co2_factor_for

CRITERIA = ("CO2", "COST", "DISTANCE")

CRITERION_TEXT = {
    "CO2": "lowest estimated CO₂",
    "COST": "lowest operating cost",
    "DISTANCE": "shortest feasible distance"
}


def _weights(df):
    if "package_weight" in df.columns:
        return df["package_weight"].fillna(0).astype(float).tolist()
    return [0.0] * len(df)


def _rank_key(criterion):
    if criterion == "CO2":
        return lambda r: (round(r["co2_kg"], 6),
                          round(r["cost"], 6),
                          round(r["distance_km"], 6))
    if criterion == "COST":
        return lambda r: (round(r["cost"], 6),
                          round(r["co2_kg"], 6),
                          round(r["distance_km"], 6))
    return lambda r: (round(r["distance_km"], 6),
                      round(r["co2_kg"], 6),
                      round(r["cost"], 6))


def compare_vehicles(
    df,
    depot,
    vehicles,
    params,
    objective="DISTANCE",
    criterion="CO2",
    matrix=None,
    optimizer=None,
    time_limit_seconds=3
):
    """
    Parameters
    ----------
    df         : delivery dataset (needs latitude, longitude, package_weight)
    depot      : index of the depot row in ``df``
    vehicles   : list of vehicle dicts (vehicle_code, vehicle_type, fuel_type,
                 fuel_efficiency_km_per_l, capacity_kg, max_range_km)
    params     : dict from ``sustainability.costs.load_parameters``
    objective  : route objective used for every vehicle's route
                 (DISTANCE / CO2 / BALANCED)
    criterion  : how the vehicle is recommended (CO2 / COST / DISTANCE)
    optimizer  : optional replacement for ``optimize_route`` (used in tests)

    Returns a dict with ``rows`` (one per vehicle), ``recommended`` (row or
    None), ``explanation`` (text) and ``notes`` (trade-off messages).
    """
    criterion = str(criterion).upper().strip()

    if criterion not in CRITERIA:
        raise ValueError("Criterion must be CO2, COST or DISTANCE.")

    if optimizer is None:
        from routing.ortools_optimizer import optimize_route as optimizer

    if matrix is None:
        matrix = build_distance_matrix(df)

    weights = _weights(df)

    # The depot receives no package, as in the optimiser.
    total_load = sum(
        w for i, w in enumerate(weights) if i != depot
    )

    route_cache = {}
    rows = []

    for vehicle in vehicles:

        fuel_type = str(vehicle.get("fuel_type") or "DIESEL").upper()
        efficiency = float(vehicle.get("fuel_efficiency_km_per_l") or 15)
        capacity = float(vehicle.get("capacity_kg") or 1000)
        max_range = float(vehicle.get("max_range_km") or 500)

        row = {
            "vehicle": vehicle,
            "vehicle_id": vehicle.get("id"),
            "vehicle_code": vehicle["vehicle_code"],
            "vehicle_type": vehicle.get("vehicle_type", ""),
            "fuel_type": fuel_type,
            "capacity_kg": capacity,
            "max_range_km": max_range,
            "feasible": False,
            "reason": "",
            "route": None,
            "distance_km": None,
            "fuel_litres": None,
            "energy_kwh": None,
            "co2_kg": None,
            "tailpipe_co2_kg": None,
            "cost": None
        }

        # ---- Check 1: capacity -------------------------------------
        if total_load > capacity:
            row["reason"] = (
                f"Capacity {capacity:,.0f} kg is below the total "
                f"package weight {total_load:,.1f} kg."
            )
            rows.append(row)
            continue

        # ---- Check 2: route + range --------------------------------
        cache_key = (round(capacity, 3), round(max_range, 3))

        if cache_key not in route_cache:
            try:
                route_cache[cache_key] = optimizer(
                    matrix,
                    depot=depot,
                    package_weights=weights,
                    vehicle_capacity_kg=capacity,
                    max_range_km=max_range,
                    objective=objective,
                    load_factor=params["load_consumption_factor"],
                    balance_weight=params["balanced_emission_weight"],
                    time_limit_seconds=time_limit_seconds
                )
            except (ValueError, RuntimeError) as error:
                route_cache[cache_key] = str(error)

        route = route_cache[cache_key]

        if isinstance(route, str):
            row["reason"] = (
                f"No feasible route within the {max_range:,.0f} km "
                f"range ({route})"
            )
            rows.append(row)
            continue

        distance = route_distance(route, matrix)

        if distance > max_range:
            row["reason"] = (
                f"Route length {distance:,.1f} km exceeds the "
                f"{max_range:,.0f} km range."
            )
            rows.append(row)
            continue

        # ---- Check 3: emissions + cost -----------------------------
        footprint = route_footprint(
            route,
            matrix,
            weights,
            capacity,
            fuel_type,
            efficiency,
            co2_factor_for(fuel_type, params),
            params
        )

        row.update(
            feasible=True,
            route=route,
            distance_km=footprint["distance_km"],
            fuel_litres=footprint["fuel_litres"],
            energy_kwh=footprint["energy_kwh"],
            co2_kg=footprint["co2_kg"],
            tailpipe_co2_kg=footprint["tailpipe_co2_kg"],
            cost=footprint["cost"]
        )

        rows.append(row)

    # ---- Check 4: recommendation -----------------------------------
    feasible = [r for r in rows if r["feasible"]]

    result = {
        "rows": rows,
        "recommended": None,
        "explanation": "",
        "notes": [],
        "criterion": criterion,
        "objective": objective
    }

    if not feasible:
        result["explanation"] = (
            "No available vehicle can complete these deliveries. "
            "See the reason shown for each vehicle."
        )
        return result

    ranked = sorted(feasible, key=_rank_key(criterion))
    best = ranked[0]
    result["recommended"] = best

    result["explanation"] = _explain(best, ranked, criterion)
    result["notes"] = _trade_off_notes(best, feasible)

    return result


def _metric_value(row, criterion):
    return {"CO2": row["co2_kg"],
            "COST": row["cost"],
            "DISTANCE": row["distance_km"]}[criterion]


def _metric_text(value, criterion):
    if criterion == "CO2":
        return f"{value:,.2f} kg CO₂"
    if criterion == "COST":
        return f"₹{value:,.2f}"
    return f"{value:,.2f} km"


def _explain(best, ranked, criterion):
    text = (
        f"{best['vehicle_code']} ({best['fuel_type']}) is recommended "
        f"for {CRITERION_TEXT[criterion]}: "
        f"{_metric_text(_metric_value(best, criterion), criterion)}."
    )

    if len(ranked) > 1:
        runner = ranked[1]
        best_value = _metric_value(best, criterion)
        runner_value = _metric_value(runner, criterion)

        if runner_value > 0 and runner_value != best_value:
            gain = (runner_value - best_value) / runner_value * 100
            text += (
                f" This is {gain:.1f}% better than the next feasible "
                f"option, {runner['vehicle_code']} "
                f"({_metric_text(runner_value, criterion)})."
            )
        elif runner_value == best_value:
            text += (
                f" It ties with {runner['vehicle_code']} on this "
                f"criterion; the tie is broken using the other metrics."
            )

    return text


def _trade_off_notes(best, feasible):
    notes = []

    cheapest = min(feasible, key=_rank_key("COST"))
    greenest = min(feasible, key=_rank_key("CO2"))
    shortest = min(feasible, key=_rank_key("DISTANCE"))

    if cheapest is not best:
        notes.append(
            f"Trade-off: {cheapest['vehicle_code']} is cheaper "
            f"(₹{cheapest['cost']:,.2f} vs ₹{best['cost']:,.2f})."
        )

    if greenest is not best:
        notes.append(
            f"Trade-off: {greenest['vehicle_code']} has lower estimated "
            f"CO₂ ({greenest['co2_kg']:,.2f} kg vs "
            f"{best['co2_kg']:,.2f} kg)."
        )

    if shortest is not best and (
        shortest["distance_km"] < best["distance_km"] - 1e-6
    ):
        notes.append(
            f"Trade-off: {shortest['vehicle_code']} drives a shorter "
            f"route ({shortest['distance_km']:,.2f} km vs "
            f"{best['distance_km']:,.2f} km)."
        )

    if best["fuel_type"] == "ELECTRIC":
        notes.append(
            "The electric vehicle's CO₂ is the estimated grid-related "
            "operating emission (kWh x grid factor); tailpipe CO₂ is "
            "zero. Manufacturing/battery emissions are not included."
        )

    return notes


def comparison_dataframe(result):
    """Table for display / download (one row per vehicle)."""
    records = []

    for r in result["rows"]:
        records.append({
            "Vehicle": r["vehicle_code"],
            "Type": r["vehicle_type"],
            "Fuel": r["fuel_type"],
            "Capacity (kg)": r["capacity_kg"],
            "Range (km)": r["max_range_km"],
            "Feasible": "Yes" if r["feasible"] else "No",
            "Distance (km)": r["distance_km"],
            "Fuel (L)": r["fuel_litres"],
            "Energy (kWh)": r["energy_kwh"],
            "Est. CO₂ (kg)": r["co2_kg"],
            "Tailpipe CO₂ (kg)": r["tailpipe_co2_kg"],
            "Cost (₹)": r["cost"],
            "Recommended": (
                "★" if r is result["recommended"] else ""
            ),
            "Reason (if infeasible)": r["reason"]
        })

    return pd.DataFrame(records)


def baseline_comparison(
    routes,
    matrix,
    package_weights,
    capacity_kg,
    fuel_type,
    efficiency,
    params
):
    """
    Compare several routes of the SAME vehicle.

    ``routes`` is an ordered dict ``{"Method name": route}`` whose LAST
    entry is the optimised route. Each baseline row also shows how much
    the optimised route improves on it (negative = optimised is worse).
    """
    co2_factor = co2_factor_for(fuel_type, params)

    names = list(routes.keys())
    footprints = {
        name: route_footprint(
            routes[name], matrix, package_weights, capacity_kg,
            fuel_type, efficiency, co2_factor, params
        )
        for name in names
    }

    optimized = footprints[names[-1]]

    def gain(base, opt):
        return (base - opt) / base * 100 if base else 0.0

    records = []

    for name in names:
        f = footprints[name]
        is_opt = name == names[-1]

        records.append({
            "Method": name,
            "Distance (km)": f["distance_km"],
            "Fuel (L)": f["fuel_litres"],
            "Energy (kWh)": f["energy_kwh"],
            "Est. CO₂ (kg)": f["co2_kg"],
            "Cost (₹)": f["cost"],
            "OR-Tools improvement: distance (%)":
                None if is_opt else gain(f["distance_km"], optimized["distance_km"]),
            "OR-Tools improvement: CO₂ (%)":
                None if is_opt else gain(f["co2_kg"], optimized["co2_kg"]),
            "OR-Tools improvement: cost (%)":
                None if is_opt else gain(f["cost"], optimized["cost"])
        })

    return pd.DataFrame(records)
