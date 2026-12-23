from sustainability.emissions import (
    vehicle_emissions,
    compare,
    load_adjusted_distance
)

from sustainability.costs import operating_cost

from routing.baseline import route_distance


def calculate(
    baseline_distance,
    optimized_distance,
    fuel_type,
    efficiency,
    co2_factor
):
    """
    Calculate route distance, fuel/energy and CO₂ metrics
    for the selected vehicle.

    Parameters
    ----------
    baseline_distance : float
        Distance of the original/unoptimized route.

    optimized_distance : float
        Distance of the OR-Tools optimized route.

    fuel_type : str
        PETROL, DIESEL or ELECTRIC.

    efficiency : float
        Vehicle fuel efficiency in km/l.

    co2_factor : float
        CO₂ emission factor in kg/litre.

    Returns
    -------
    dict
        Complete route and sustainability metrics.
    """

    baseline_distance = float(baseline_distance)
    optimized_distance = float(optimized_distance)

    # ------------------------------------------------------------
    # VEHICLE-SPECIFIC SUSTAINABILITY CALCULATIONS
    # ------------------------------------------------------------

    baseline_energy = vehicle_emissions(
        baseline_distance,
        fuel_type,
        efficiency,
        co2_factor
    )

    optimized_energy = vehicle_emissions(
        optimized_distance,
        fuel_type,
        efficiency,
        co2_factor
    )

    # ------------------------------------------------------------
    # DISTANCE SAVINGS
    # ------------------------------------------------------------

    distance_saved, distance_pct = compare(
        baseline_distance,
        optimized_distance
    )

    # ------------------------------------------------------------
    # FUEL SAVINGS
    # ------------------------------------------------------------

    baseline_fuel = baseline_energy["fuel_litres"]
    optimized_fuel = optimized_energy["fuel_litres"]

    fuel_saved, fuel_pct = compare(
        baseline_fuel,
        optimized_fuel
    )

    # ------------------------------------------------------------
    # CO₂ SAVINGS
    # ------------------------------------------------------------

    baseline_co2 = baseline_energy["co2_kg"]
    optimized_co2 = optimized_energy["co2_kg"]

    co2_saved, co2_pct = compare(
        baseline_co2,
        optimized_co2
    )

    # ------------------------------------------------------------
    # RETURN COMPLETE METRICS
    # ------------------------------------------------------------

    return {
        "baseline_distance": baseline_distance,
        "optimized_distance": optimized_distance,

        "distance_saved": distance_saved,
        "distance_pct": distance_pct,

        "fuel_type": fuel_type,

        "baseline_fuel": baseline_fuel,
        "optimized_fuel": optimized_fuel,

        "fuel_saved": fuel_saved,
        "fuel_pct": fuel_pct,

        "baseline_co2": baseline_co2,
        "optimized_co2": optimized_co2,

        "co2_saved": co2_saved,
        "co2_pct": co2_pct,

        "baseline_energy": baseline_energy,
        "optimized_energy": optimized_energy
    }


def route_footprint(
    route,
    matrix,
    package_weights,
    capacity_kg,
    fuel_type,
    efficiency,
    co2_factor,
    params
):
    """
    Distance, fuel/energy, operating CO₂ and operating cost of ONE route.

    Fuel/energy and CO₂ are computed from the load-aware effective
    distance (see ``load_adjusted_distance``). For ELECTRIC vehicles,
    CO₂ is the estimated grid-related operating emission
    (kWh x grid factor); tailpipe CO₂ is zero.
    """
    distance = route_distance(route, matrix)

    effective_km = load_adjusted_distance(
        route,
        matrix,
        package_weights,
        capacity_kg,
        params["load_consumption_factor"]
    )

    emissions = vehicle_emissions(
        effective_km,
        fuel_type,
        efficiency,
        co2_factor,
        ev_kwh_per_km=params["ev_kwh_per_km"],
        grid_co2_kg_per_kwh=params["grid_co2_kg_per_kwh"]
    )

    fuel_litres = emissions["fuel_litres"]
    energy_kwh = emissions["energy_consumption"] or 0.0

    return {
        "distance_km": distance,
        "effective_km": effective_km,
        "fuel_litres": fuel_litres,
        "energy_kwh": energy_kwh,
        "co2_kg": emissions["co2_kg"],
        "tailpipe_co2_kg": emissions["tailpipe_co2_kg"],
        "cost": operating_cost(
            fuel_type,
            fuel_litres,
            energy_kwh,
            params
        )
    }


def calculate_route_metrics(
    baseline_route,
    optimized_route,
    matrix,
    package_weights,
    capacity_kg,
    fuel_type,
    efficiency,
    co2_factor,
    params
):
    """
    Vehicle-, load- and cost-aware replacement for ``calculate``.

    Returns every key produced by ``calculate`` (so the Analytics, Map
    and Reports pages keep working) plus energy, cost and tailpipe
    fields.
    """
    base = route_footprint(
        baseline_route, matrix, package_weights, capacity_kg,
        fuel_type, efficiency, co2_factor, params
    )

    opt = route_footprint(
        optimized_route, matrix, package_weights, capacity_kg,
        fuel_type, efficiency, co2_factor, params
    )

    distance_saved, distance_pct = compare(
        base["distance_km"], opt["distance_km"]
    )
    fuel_saved, fuel_pct = compare(
        base["fuel_litres"], opt["fuel_litres"]
    )
    co2_saved, co2_pct = compare(
        base["co2_kg"], opt["co2_kg"]
    )
    cost_saved, cost_pct = compare(
        base["cost"], opt["cost"]
    )
    energy_saved, energy_pct = compare(
        base["energy_kwh"], opt["energy_kwh"]
    )

    return {
        "baseline_distance": base["distance_km"],
        "optimized_distance": opt["distance_km"],
        "distance_saved": distance_saved,
        "distance_pct": distance_pct,

        "fuel_type": fuel_type,

        "baseline_fuel": base["fuel_litres"],
        "optimized_fuel": opt["fuel_litres"],
        "fuel_saved": fuel_saved,
        "fuel_pct": fuel_pct,

        "baseline_co2": base["co2_kg"],
        "optimized_co2": opt["co2_kg"],
        "co2_saved": co2_saved,
        "co2_pct": co2_pct,

        # --- additional fields -------------------------------------
        "baseline_energy_kwh": base["energy_kwh"],
        "optimized_energy_kwh": opt["energy_kwh"],
        "energy_saved_kwh": energy_saved,
        "energy_pct": energy_pct,

        "baseline_cost": base["cost"],
        "optimized_cost": opt["cost"],
        "cost_saved": cost_saved,
        "cost_pct": cost_pct,

        "baseline_tailpipe_co2": base["tailpipe_co2_kg"],
        "optimized_tailpipe_co2": opt["tailpipe_co2_kg"],

        "baseline_effective_km": base["effective_km"],
        "optimized_effective_km": opt["effective_km"]
    }
