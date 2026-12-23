import streamlit as st

from database.db import query, execute
from auth.auth import log_activity
from sustainability.costs import DEFAULT_PARAMETERS


def render_system_settings():

    # ============================================================
    # SECURITY CHECK
    # ============================================================

    user = st.session_state.get("user")

    if not user or user.get("role") != "ADMIN":
        st.error(
            "Access denied. Administrator privileges are required."
        )
        return

    # ============================================================
    # PAGE HEADER
    # ============================================================

    st.markdown(
        '<div class="eyebrow">ADMINISTRATION</div>'
        '<div class="hero">System Settings</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Configure sustainability and route optimization parameters "
        "used by the EcoRoute application."
    )

    # ============================================================
    # LOAD CURRENT SETTINGS
    # ============================================================

    try:

        settings_rows = query(
            """
            SELECT setting_key, setting_value
            FROM system_settings
            ORDER BY setting_key
            """
        )

        settings = {
            row["setting_key"]: row["setting_value"]
            for row in settings_rows
        }

    except Exception as e:

        st.error(
            f"Unable to load system settings: {e}"
        )
        return

    # ============================================================
    # SUSTAINABILITY SETTINGS
    # ============================================================

    st.markdown("### Sustainability Settings")

    st.caption(
        "These values are used by the project's simplified "
        "tailpipe-emission model."
    )

    current_co2 = float(
        settings.get(
            "co2_kg_per_litre",
            2.31
        )
    )

    current_petrol = float(
        settings.get(
            "petrol_co2_kg_per_litre",
            2.31
        )
    )

    current_diesel = float(
        settings.get(
            "diesel_co2_kg_per_litre",
            2.68
        )
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        co2_factor = st.number_input(
            "Default CO₂ Factor (kg/L)",
            min_value=0.0,
            value=current_co2,
            step=0.01,
            format="%.2f"
        )

    with col2:

        petrol_factor = st.number_input(
            "Petrol CO₂ Factor (kg/L)",
            min_value=0.0,
            value=current_petrol,
            step=0.01,
            format="%.2f"
        )

    with col3:

        diesel_factor = st.number_input(
            "Diesel CO₂ Factor (kg/L)",
            min_value=0.0,
            value=current_diesel,
            step=0.01,
            format="%.2f"
        )

    # ============================================================
    # ROUTE SETTINGS
    # ============================================================

    st.markdown("### Route Optimization Settings")

    st.caption(
        "Default parameters used when vehicle-specific values "
        "are not available."
    )

    current_default_range = float(
        settings.get(
            "default_max_range_km",
            500
        )
    )

    current_default_capacity = float(
        settings.get(
            "default_vehicle_capacity_kg",
            1000
        )
    )

    col1, col2 = st.columns(2)

    with col1:

        default_range = st.number_input(
            "Default Maximum Range (km)",
            min_value=1.0,
            value=current_default_range,
            step=25.0
        )

    with col2:

        default_capacity = st.number_input(
            "Default Vehicle Capacity (kg)",
            min_value=1.0,
            value=current_default_capacity,
            step=50.0
        )

    # ============================================================
    # COST, ELECTRIC-VEHICLE AND LOAD-MODEL SETTINGS
    # ============================================================

    st.markdown("### Cost & Energy Model")

    st.caption(
        "Used by the vehicle comparison engine and the operating-cost "
        "estimates. These are assumptions - update them with current "
        "local values and cite the source in your report."
    )

    def setting(key):
        try:
            return float(
                settings.get(key, DEFAULT_PARAMETERS[key])
            )
        except (TypeError, ValueError):
            return float(DEFAULT_PARAMETERS[key])

    col1, col2, col3 = st.columns(3)

    with col1:

        petrol_price = st.number_input(
            "Petrol price (₹/L)",
            min_value=0.0,
            value=setting("petrol_price_per_litre"),
            step=1.0
        )

    with col2:

        diesel_price = st.number_input(
            "Diesel price (₹/L)",
            min_value=0.0,
            value=setting("diesel_price_per_litre"),
            step=1.0
        )

    with col3:

        electricity_price = st.number_input(
            "Electricity price (₹/kWh)",
            min_value=0.0,
            value=setting("electricity_price_per_kwh"),
            step=0.5
        )

    col1, col2 = st.columns(2)

    with col1:

        ev_kwh_per_km = st.number_input(
            "EV energy use (kWh/km)",
            min_value=0.0,
            value=setting("ev_kwh_per_km"),
            step=0.01,
            format="%.3f"
        )

    with col2:

        grid_factor = st.number_input(
            "Grid emission factor (kg CO₂/kWh)",
            min_value=0.0,
            value=setting("grid_co2_kg_per_kwh"),
            step=0.01,
            format="%.3f"
        )

    st.markdown("#### Load-aware consumption & objective")

    col1, col2 = st.columns(2)

    with col1:

        load_factor = st.number_input(
            "Extra consumption when fully loaded (0.25 = +25%)",
            min_value=0.0,
            max_value=2.0,
            value=setting("load_consumption_factor"),
            step=0.05,
            format="%.2f"
        )

    with col2:

        balanced_weight = st.number_input(
            "BALANCED objective: weight of CO₂ term (0-1)",
            min_value=0.0,
            max_value=1.0,
            value=min(setting("balanced_emission_weight"), 1.0),
            step=0.05,
            format="%.2f"
        )

    # ============================================================
    # SAVE SETTINGS
    # ============================================================

    st.divider()

    if st.button(
        "Save System Settings",
        type="primary",
        use_container_width=True
    ):

        try:

            # ----------------------------------------------------
            # CO₂ FACTOR
            # ----------------------------------------------------

            execute(
                """
                INSERT INTO system_settings
                (setting_key, setting_value)
                VALUES(%s,%s)
                ON DUPLICATE KEY UPDATE
                setting_value=VALUES(setting_value)
                """,
                (
                    "co2_kg_per_litre",
                    str(co2_factor)
                )
            )

            # ----------------------------------------------------
            # PETROL FACTOR
            # ----------------------------------------------------

            execute(
                """
                INSERT INTO system_settings
                (setting_key, setting_value)
                VALUES(%s,%s)
                ON DUPLICATE KEY UPDATE
                setting_value=VALUES(setting_value)
                """,
                (
                    "petrol_co2_kg_per_litre",
                    str(petrol_factor)
                )
            )

            # ----------------------------------------------------
            # DIESEL FACTOR
            # ----------------------------------------------------

            execute(
                """
                INSERT INTO system_settings
                (setting_key, setting_value)
                VALUES(%s,%s)
                ON DUPLICATE KEY UPDATE
                setting_value=VALUES(setting_value)
                """,
                (
                    "diesel_co2_kg_per_litre",
                    str(diesel_factor)
                )
            )

            # ----------------------------------------------------
            # DEFAULT RANGE
            # ----------------------------------------------------

            execute(
                """
                INSERT INTO system_settings
                (setting_key, setting_value)
                VALUES(%s,%s)
                ON DUPLICATE KEY UPDATE
                setting_value=VALUES(setting_value)
                """,
                (
                    "default_max_range_km",
                    str(default_range)
                )
            )

            # ----------------------------------------------------
            # DEFAULT CAPACITY
            # ----------------------------------------------------

            execute(
                """
                INSERT INTO system_settings
                (setting_key, setting_value)
                VALUES(%s,%s)
                ON DUPLICATE KEY UPDATE
                setting_value=VALUES(setting_value)
                """,
                (
                    "default_vehicle_capacity_kg",
                    str(default_capacity)
                )
            )

            # ----------------------------------------------------
            # COST / EV / LOAD-MODEL SETTINGS
            # ----------------------------------------------------

            for key, value in {
                "petrol_price_per_litre": petrol_price,
                "diesel_price_per_litre": diesel_price,
                "electricity_price_per_kwh": electricity_price,
                "ev_kwh_per_km": ev_kwh_per_km,
                "grid_co2_kg_per_kwh": grid_factor,
                "load_consumption_factor": load_factor,
                "balanced_emission_weight": balanced_weight
            }.items():

                execute(
                    """
                    INSERT INTO system_settings
                    (setting_key, setting_value)
                    VALUES(%s,%s)
                    ON DUPLICATE KEY UPDATE
                    setting_value=VALUES(setting_value)
                    """,
                    (key, str(value))
                )

            # ----------------------------------------------------
            # ACTIVITY LOG
            # ----------------------------------------------------

            log_activity(
                "SYSTEM_SETTINGS_UPDATED",
                "Administrator updated system configuration."
            )

            st.success(
                "System settings saved successfully."
            )

            st.rerun()

        except Exception as e:

            st.error(
                f"Unable to save settings: {e}"
            )

    # ============================================================
    # INFORMATION PANEL
    # ============================================================

    st.markdown("### Configuration Notes")

    st.info(
        "Vehicle-specific capacity and maximum-range values "
        "configured under Fleet Management take priority during "
        "route optimization. Fuel type is used for sustainability "
        "calculations."
    )

    st.warning(
        "Electric vehicles have zero tailpipe CO₂. Their estimated "
        "operating CO₂ is energy used (kWh/km × distance) multiplied "
        "by the grid emission factor above. Lifecycle (manufacturing "
        "and battery) emissions are not included."
    )