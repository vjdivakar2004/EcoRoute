import streamlit as st

from database.db import query, execute
from auth.auth import log_activity


def render_fleet_management():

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
        '<div class="hero">Fleet Management</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Register delivery vehicles, manage fleet status, "
        "and assign vehicles to Operations users."
    )

    # ============================================================
    # LOAD FLEET
    # ============================================================

    try:

        fleet = query(
            """
            SELECT
                v.*,
                u.name AS assigned_user_name,
                u.email AS assigned_user_email
            FROM vehicles v
            LEFT JOIN users u
                ON v.assigned_user_id = u.id
            ORDER BY v.created_at DESC
            """
        )

    except Exception as e:

        st.error(
            f"Unable to load fleet data: {e}"
        )
        return

    # ============================================================
    # FLEET SUMMARY
    # ============================================================

    total_vehicles = len(fleet)

    active_vehicles = sum(
        1
        for v in fleet
        if v.get("status") == "Active"
    )

    electric_vehicles = sum(
        1
        for v in fleet
        if v.get("fuel_type") == "ELECTRIC"
    )

    assigned_vehicles = sum(
        1
        for v in fleet
        if v.get("assigned_user_id") is not None
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Registered Vehicles",
            total_vehicles
        )

    with c2:
        st.metric(
            "Active Vehicles",
            active_vehicles
        )

    with c3:
        st.metric(
            "Electric Vehicles",
            electric_vehicles
        )

    with c4:
        st.metric(
            "Assigned Vehicles",
            assigned_vehicles
        )

    st.divider()

    # ============================================================
    # REGISTER NEW VEHICLE
    # ============================================================

    st.markdown("### Register New Vehicle")

    st.caption(
        "Add a vehicle to the fleet and optionally assign it "
        "to an active Operations user."
    )

    # ------------------------------------------------------------
    # LOAD ACTIVE OPERATIONS USERS
    # ------------------------------------------------------------

    operations_users = query(
        """
        SELECT
            id,
            name,
            email
        FROM users
        WHERE role='OPERATIONS'
          AND active=TRUE
        ORDER BY name
        """
    )

    with st.expander(
        "➕ Register New Vehicle",
        expanded=False
    ):

        with st.form("register_vehicle"):

            col1, col2 = st.columns(2)

            # ----------------------------------------------------
            # VEHICLE INFORMATION
            # ----------------------------------------------------

            with col1:

                vehicle_code = st.text_input(
                    "Vehicle Code",
                    placeholder="e.g. KA53MG1234"
                )

                vehicle_type = st.selectbox(
                    "Vehicle Type",
                    [
                        "Delivery Van",
                        "Mini Truck",
                        "Light Commercial Vehicle",
                        "Heavy Truck",
                        "Two Wheeler"
                    ]
                )

                fuel_type = st.selectbox(
                    "Energy / Fuel Type",
                    [
                        "PETROL",
                        "DIESEL",
                        "ELECTRIC"
                    ]
                )

            # ----------------------------------------------------
            # VEHICLE CAPACITY / RANGE
            # ----------------------------------------------------

            with col2:

                efficiency = st.number_input(
                    "Fuel Efficiency (km/l)",
                    min_value=0.1,
                    value=15.0,
                    step=0.5
                )

                capacity = st.number_input(
                    "Capacity (kg)",
                    min_value=1.0,
                    value=1000.0,
                    step=50.0
                )

                max_range = st.number_input(
                    "Maximum Range (km)",
                    min_value=1.0,
                    value=500.0,
                    step=25.0
                )

            # ----------------------------------------------------
            # VEHICLE ASSIGNMENT
            # ----------------------------------------------------

            assignment_options = {
                "Unassigned": None
            }

            for op in operations_users:

                assignment_options[
                    f"{op['name']} • {op['email']}"
                ] = op["id"]

            assigned_operator = st.selectbox(
                "Assign Vehicle To",
                list(assignment_options.keys())
            )

            # ----------------------------------------------------
            # REGISTER
            # ----------------------------------------------------

            register = st.form_submit_button(
                "Register Vehicle",
                type="primary",
                use_container_width=True
            )

            if register:

                # ------------------------------------------------
                # VALIDATION
                # ------------------------------------------------

                if not vehicle_code.strip():

                    st.error(
                        "Please enter a vehicle code."
                    )

                else:

                    # --------------------------------------------
                    # CHECK DUPLICATE VEHICLE
                    # --------------------------------------------

                    existing_vehicle = query(
                        """
                        SELECT id
                        FROM vehicles
                        WHERE vehicle_code=%s
                        """,
                        (
                            vehicle_code.strip().upper(),
                        )
                    )

                    if existing_vehicle:

                        st.error(
                            "This vehicle code already exists."
                        )

                    else:

                        # ----------------------------------------
                        # INSERT VEHICLE
                        # ----------------------------------------

                        execute(
                            """
                            INSERT INTO vehicles
                            (
                                vehicle_code,
                                fuel_type,
                                vehicle_type,
                                fuel_efficiency_km_per_l,
                                capacity_kg,
                                max_range_km,
                                status,
                                assigned_user_id
                            )
                            VALUES(
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                'Active',
                                %s
                            )
                            """,
                            (
                                vehicle_code.strip().upper(),
                                fuel_type,
                                vehicle_type,
                                efficiency,
                                capacity,
                                max_range,
                                assignment_options[
                                    assigned_operator
                                ]
                            )
                        )

                        # ----------------------------------------
                        # ACTIVITY LOG
                        # ----------------------------------------

                        log_activity(
                            "VEHICLE_CREATED",
                            f"Vehicle "
                            f"{vehicle_code.strip().upper()} "
                            f"registered"
                        )

                        st.success(
                            f"Vehicle "
                            f"{vehicle_code.strip().upper()} "
                            f"registered successfully."
                        )

                        st.rerun()

    # ============================================================
    # FLEET DIRECTORY
    # ============================================================

    st.markdown("### Fleet Directory")

    st.caption(
        "View vehicle specifications, assigned operators "
        "and fleet status."
    )

    if not fleet:

        st.info(
            "No vehicles registered."
        )

        return

    # ============================================================
    # LOAD OPERATIONS USERS FOR ASSIGNMENT
    # ============================================================

    operations_users = query(
        """
        SELECT
            id,
            name,
            email
        FROM users
        WHERE role='OPERATIONS'
          AND active=TRUE
        ORDER BY name
        """
    )

    assignment_options = {
        "Unassigned": None
    }

    for op in operations_users:

        assignment_options[
            f"{op['name']} • {op['email']}"
        ] = op["id"]

    # ============================================================
    # DISPLAY VEHICLES
    # ============================================================

    for v in fleet:

        fuel = v.get(
            "fuel_type",
            "DIESEL"
        )

        status = v.get(
            "status",
            "Active"
        )

        # --------------------------------------------------------
        # FUEL LABEL
        # --------------------------------------------------------

        if fuel == "ELECTRIC":

            fuel_label = "⚡ ELECTRIC"

        elif fuel == "PETROL":

            fuel_label = "⛽ PETROL"

        else:

            fuel_label = "🛢️ DIESEL"

        # --------------------------------------------------------
        # ASSIGNED OPERATOR
        # --------------------------------------------------------

        assigned_name = (
            v.get("assigned_user_name")
            or "Unassigned"
        )

        # --------------------------------------------------------
        # VEHICLE CARD
        # --------------------------------------------------------

        with st.container(border=True):

            col1, col2, col3, col4 = st.columns(
                [2, 2, 2, 2]
            )

            # ----------------------------------------------------
            # VEHICLE INFORMATION
            # ----------------------------------------------------

            with col1:

                st.markdown(
                    f"**{v.get('vehicle_code')}**"
                )

                st.caption(
                    v.get(
                        "vehicle_type",
                        ""
                    )
                )

                st.markdown(
                    fuel_label
                )

            # ----------------------------------------------------
            # CAPACITY / RANGE
            # ----------------------------------------------------

            with col2:

                st.markdown(
                    "**Capacity**  \n"
                    f"{float(v.get('capacity_kg') or 0):,.0f} kg"
                )

                st.caption(
                    f"Range: "
                    f"{float(v.get('max_range_km') or 0):,.0f} km"
                )

            # ----------------------------------------------------
            # EFFICIENCY / STATUS
            # ----------------------------------------------------

            with col3:

                if fuel == "ELECTRIC":

                    st.markdown(
                        "**Efficiency**  \n"
                        f"{float(v.get('fuel_efficiency_km_per_l') or 0):.1f} "
                        "km/l equivalent"
                    )

                else:

                    st.markdown(
                        "**Efficiency**  \n"
                        f"{float(v.get('fuel_efficiency_km_per_l') or 0):.1f} "
                        "km/l"
                    )

                st.caption(
                    f"Status: {status}"
                )

            # ----------------------------------------------------
            # ASSIGNMENT
            # ----------------------------------------------------

            with col4:

                st.markdown(
                    "**Assigned Operator**"
                )

                st.caption(
                    assigned_name
                )

                # -----------------------------------------------
                # FIND CURRENT ASSIGNMENT
                # -----------------------------------------------

                current_id = v.get(
                    "assigned_user_id"
                )

                current_label = "Unassigned"

                for label, operator_id in assignment_options.items():

                    if operator_id == current_id:

                        current_label = label
                        break

                # -----------------------------------------------
                # ASSIGNMENT SELECTOR
                # -----------------------------------------------

                selected_assignment = st.selectbox(
                    "Assign",
                    list(assignment_options.keys()),
                    index=list(
                        assignment_options.keys()
                    ).index(current_label),
                    key=f"assign_vehicle_{v['id']}",
                    label_visibility="collapsed"
                )

                # -----------------------------------------------
                # SAVE ASSIGNMENT
                # -----------------------------------------------

                if st.button(
                    "Save Assignment",
                    key=f"save_assignment_{v['id']}",
                    use_container_width=True
                ):

                    execute(
                        """
                        UPDATE vehicles
                        SET assigned_user_id=%s
                        WHERE id=%s
                        """,
                        (
                            assignment_options[
                                selected_assignment
                            ],
                            v["id"]
                        )
                    )

                    log_activity(
                        "VEHICLE_ASSIGNED",
                        f"{v['vehicle_code']} "
                        f"assigned to "
                        f"{selected_assignment}"
                    )

                    st.success(
                        "Vehicle assignment updated."
                    )

                    st.rerun()

                # -----------------------------------------------
                # ACTIVATE / DEACTIVATE
                # -----------------------------------------------

                toggle_label = (
                    "Deactivate"
                    if status == "Active"
                    else "Activate"
                )

                if st.button(
                    toggle_label,
                    key=f"toggle_vehicle_{v['id']}",
                    use_container_width=True
                ):

                    new_status = (
                        "Inactive"
                        if status == "Active"
                        else "Active"
                    )

                    execute(
                        """
                        UPDATE vehicles
                        SET status=%s
                        WHERE id=%s
                        """,
                        (
                            new_status,
                            v["id"]
                        )
                    )

                    log_activity(
                        "VEHICLE_STATUS_CHANGED",
                        f"{v['vehicle_code']} "
                        f"set to {new_status}"
                    )

                    st.rerun()