"""
Operating-cost model and configurable sustainability parameters.

All values are *assumptions* stored in the ``system_settings`` table and
editable from System Settings (Administrator). The defaults below are only
placeholders so the application works before the administrator has changed
anything - replace them with current local prices/factors and cite the source
in your project report.

Scope of the cost model: fuel / electricity cost only. It does NOT include
driver wages, maintenance, tolls, insurance or vehicle depreciation.
"""

DEFAULT_PARAMETERS = {
    # --- fuel / electricity prices (Rs) -------------------------------
    "petrol_price_per_litre": 100.0,
    "diesel_price_per_litre": 90.0,
    "electricity_price_per_kwh": 8.0,

    # --- electric-vehicle model ---------------------------------------
    "ev_kwh_per_km": 0.20,            # energy use of the EV per km
    "grid_co2_kg_per_kwh": 0.71,      # grid emission factor (verify locally)

    # --- fuel CO2 factors (kg CO2 per litre) --------------------------
    "co2_kg_per_litre": 2.31,
    "petrol_co2_kg_per_litre": 2.31,
    "diesel_co2_kg_per_litre": 2.68,

    # --- load-aware consumption / optimisation objective --------------
    # A fully loaded vehicle consumes (1 + load_consumption_factor) times
    # the fuel/energy per km of an empty one. 0 disables the load model.
    "load_consumption_factor": 0.25,
    # Weight of the CO2 term in the BALANCED objective (0..1).
    "balanced_emission_weight": 0.5,
}


def load_parameters(query_fn=None):
    """
    Read the parameters from ``system_settings``.

    Missing keys, invalid numbers or a database error fall back to
    ``DEFAULT_PARAMETERS`` so the optimiser page never crashes because of
    a missing setting.
    """
    params = dict(DEFAULT_PARAMETERS)

    try:
        if query_fn is None:
            from database.db import query as query_fn

        rows = query_fn(
            "SELECT setting_key, setting_value FROM system_settings"
        )
    except Exception:
        return params

    for row in rows:
        key = row["setting_key"]

        if key in params:
            try:
                params[key] = float(row["setting_value"])
            except (TypeError, ValueError):
                pass

    return params


def co2_factor_for(fuel_type, params):
    """Return the CO2 factor (kg/L) that applies to a fuel type."""
    fuel_type = str(fuel_type).upper().strip()

    if fuel_type == "PETROL":
        return params["petrol_co2_kg_per_litre"]

    if fuel_type == "DIESEL":
        return params["diesel_co2_kg_per_litre"]

    return params["co2_kg_per_litre"]


def operating_cost(fuel_type, fuel_litres, energy_kwh, params):
    """
    Estimated fuel/electricity cost (Rs) of a route.

    PETROL / DIESEL : litres x price per litre
    ELECTRIC        : kWh    x electricity price per kWh
    """
    fuel_type = str(fuel_type).upper().strip()

    if fuel_type == "ELECTRIC":
        return float(energy_kwh or 0.0) * params["electricity_price_per_kwh"]

    if fuel_type == "PETROL":
        return float(fuel_litres) * params["petrol_price_per_litre"]

    if fuel_type == "DIESEL":
        return float(fuel_litres) * params["diesel_price_per_litre"]

    raise ValueError("Unsupported fuel type for cost calculation.")
