def fuel(distance, efficiency):
    """
    Calculate fuel consumed for a petrol/diesel vehicle.

    Parameters
    ----------
    distance : float
        Distance travelled in kilometres.

    efficiency : float
        Vehicle fuel efficiency in kilometres per litre.

    Returns
    -------
    float
        Fuel consumed in litres.
    """

    distance = float(distance)
    efficiency = float(efficiency)

    if distance < 0:
        raise ValueError(
            "Distance cannot be negative."
        )

    if efficiency <= 0:
        raise ValueError(
            "Fuel efficiency must be greater than zero."
        )

    return distance / efficiency


def co2(fuel_litres, factor):
    """
    Calculate estimated tailpipe CO₂ emissions.

    Parameters
    ----------
    fuel_litres : float
        Fuel consumed in litres.

    factor : float
        CO₂ emission factor in kg per litre.

    Returns
    -------
    float
        Estimated CO₂ emissions in kilograms.
    """

    fuel_litres = float(fuel_litres)
    factor = float(factor)

    if fuel_litres < 0:
        raise ValueError(
            "Fuel consumption cannot be negative."
        )

    if factor < 0:
        raise ValueError(
            "CO₂ factor cannot be negative."
        )

    return fuel_litres * factor


def vehicle_emissions(
    distance,
    fuel_type,
    efficiency,
    co2_factor,
    ev_kwh_per_km=None,
    grid_co2_kg_per_kwh=None
):
    """
    Calculate fuel/energy consumption and estimated
    tailpipe CO₂ for a specific vehicle.

    Supported fuel types:
        PETROL
        DIESEL
        ELECTRIC

    ELECTRIC vehicles:
        - have zero liquid fuel consumption and zero tailpipe CO₂
        - if ev_kwh_per_km and grid_co2_kg_per_kwh are supplied,
          electricity use (kWh) and the grid-related operating CO₂
          are estimated:  kWh = distance x ev_kwh_per_km,
          CO₂ = kWh x grid_co2_kg_per_kwh
        - if they are not supplied, the original behaviour is kept
          (zero CO₂).

    This is an operating-emissions model. It does not calculate
    full lifecycle (manufacturing / battery) emissions.
    """

    fuel_type = str(fuel_type).upper().strip()

    distance = float(distance)
    efficiency = float(efficiency)
    co2_factor = float(co2_factor)

    if distance < 0:
        raise ValueError(
            "Distance cannot be negative."
        )

    if fuel_type == "ELECTRIC":

        if ev_kwh_per_km is not None and grid_co2_kg_per_kwh is not None:

            ev_kwh_per_km = float(ev_kwh_per_km)
            grid_co2_kg_per_kwh = float(grid_co2_kg_per_kwh)

            if ev_kwh_per_km < 0 or grid_co2_kg_per_kwh < 0:
                raise ValueError(
                    "EV energy use and grid emission factor "
                    "cannot be negative."
                )

            energy_kwh = distance * ev_kwh_per_km

            return {
                "fuel_type": "ELECTRIC",
                "fuel_litres": 0.0,
                "energy_consumption": energy_kwh,
                "co2_kg": energy_kwh * grid_co2_kg_per_kwh,
                "tailpipe_co2_kg": 0.0
            }

        return {
            "fuel_type": "ELECTRIC",
            "fuel_litres": 0.0,
            "energy_consumption": None,
            "co2_kg": 0.0,
            "tailpipe_co2_kg": 0.0
        }

    if fuel_type not in ("PETROL", "DIESEL"):

        raise ValueError(
            "Unsupported fuel type. "
            "Use PETROL, DIESEL or ELECTRIC."
        )

    fuel_litres = fuel(
        distance,
        efficiency
    )

    emissions = co2(
        fuel_litres,
        co2_factor
    )

    return {
        "fuel_type": fuel_type,
        "fuel_litres": fuel_litres,
        "energy_consumption": None,
        "co2_kg": emissions,
        "tailpipe_co2_kg": emissions
    }


def compare(base, opt):
    """
    Compare baseline and optimized values.

    Returns
    -------
    tuple
        Absolute savings and percentage savings.
    """

    base = float(base)
    opt = float(opt)

    saved = base - opt

    percentage = (
        saved / base * 100
        if base
        else 0
    )

    return saved, percentage


def load_adjusted_distance(
    route,
    matrix,
    package_weights,
    capacity_kg,
    load_factor
):
    """
    Load-aware "effective distance" of a route (km).

    A vehicle carrying more payload uses more fuel/energy per km.
    The model is:

        consumption per km = base x (1 + load_factor x load / capacity)

    where ``load`` is the payload still on board when the vehicle
    leaves a stop. Packages are removed from the load once delivered,
    and the final return leg to the depot is empty.

    The returned value is  SUM( distance(leg) x (1 + k x load / capacity) )
    so it can be passed to ``vehicle_emissions`` exactly like a normal
    distance. With load_factor = 0 it equals the plain route distance.

    The depot's own package weight is ignored (nothing is delivered
    to the depot).
    """
    load_factor = float(load_factor or 0.0)

    if load_factor < 0:
        raise ValueError("Load factor cannot be negative.")

    depot = route[0]

    weights = []

    for index, value in enumerate(package_weights):
        try:
            weight = float(value)
        except (TypeError, ValueError):
            weight = 0.0

        weights.append(0.0 if index == depot else max(weight, 0.0))

    delivered_nodes = [node for node in route[1:] if node != depot]

    load = sum(weights[node] for node in delivered_nodes)

    denominator = float(capacity_kg or 0.0)

    if denominator <= 0:
        denominator = max(load, 1.0)

    total = 0.0

    for start, end in zip(route[:-1], route[1:]):

        leg = float(matrix[start][end])

        total += leg * (1.0 + load_factor * load / denominator)

        if end != depot:
            load -= weights[end]

    return total
