import bcrypt
import streamlit as st

from database.db import query, execute
from auth.auth import log_activity


def render_admin():

    # ============================================================
    # SECURITY CHECK
    # ============================================================

    user = st.session_state.get("user")

    if not user or user.get("role") != "ADMIN":
        st.error("Access denied. Administrator privileges are required.")
        return

    # ============================================================
    # PAGE HEADER
    # ============================================================

    st.markdown(
        '<div class="eyebrow">ADMINISTRATION CENTER</div>'
        '<div class="hero">Fleet & User Management</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Manage operations users, delivery vehicles, assignments, "
        "system parameters and audit activity."
    )

    # ============================================================
    # TOP SUMMARY
    # ============================================================

    try:
        users = query("""
            SELECT *
            FROM users
            ORDER BY created_at DESC
        """)

        vehicles = query("""
            SELECT *
            FROM vehicles
            ORDER BY created_at DESC
        """)

        active_users = sum(
            1 for u in users
            if u.get("active")
        )

        active_vehicles = sum(
            1 for v in vehicles
            if v.get("status") == "Active"
        )

        electric_vehicles = sum(
            1 for v in vehicles
            if v.get("fuel_type") == "ELECTRIC"
        )

    except Exception as e:
        st.error(f"Unable to load administration data: {e}")
        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Users",
        len(users)
    )

    c2.metric(
        "Active Users",
        active_users
    )

    c3.metric(
        "Active Vehicles",
        active_vehicles
    )

    c4.metric(
        "Electric Vehicles",
        electric_vehicles
    )

    st.divider()

    # ============================================================
    # ADMIN TABS
    # ============================================================

    tab_users, tab_fleet, tab_settings, tab_activity = st.tabs(
        [
            "👥 User Management",
            "🚚 Fleet Management",
            "⚙️ System Settings",
            "📋 Activity Log"
        ]
    )

    # ============================================================
    # USER MANAGEMENT
    # ============================================================

    with tab_users:

        st.markdown("### Operations Users")
        st.caption(
            "Create and manage users who operate the delivery and "
            "route optimization workspace."
        )

        with st.expander(
            "➕ Create Operations User",
            expanded=False
        ):

            with st.form("create_operations_user"):

                col1, col2 = st.columns(2)

                with col1:
                    name = st.text_input(
                        "Full Name",
                        placeholder="e.g. Rahul Sharma"
                    )

                    email = st.text_input(
                        "Email",
                        placeholder="operator@company.com"
                    )

                with col2:
                    password = st.text_input(
                        "Temporary Password",
                        type="password",
                        placeholder="Enter temporary password"
                    )

                    active = st.checkbox(
                        "Activate account",
                        value=True
                    )

                create_user = st.form_submit_button(
                    "Create Operations User",
                    type="primary",
                    use_container_width=True
                )

                if create_user:

                    if not name.strip():
                        st.error("Please enter the user's name.")

                    elif not email.strip():
                        st.error("Please enter an email address.")

                    elif not password:
                        st.error("Please enter a temporary password.")

                    else:

                        existing = query(
                            """
                            SELECT id
                            FROM users
                            WHERE email=%s
                            """,
                            (email.strip(),)
                        )

                        if existing:

                            st.error(
                                "A user with this email already exists."
                            )

                        else:

                            password_hash = bcrypt.hashpw(
                                password.encode(),
                                bcrypt.gensalt()
                            ).decode()

                            execute(
                                """
                                INSERT INTO users
                                (
                                    name,
                                    email,
                                    password_hash,
                                    role,
                                    active
                                )
                                VALUES(%s,%s,%s,'OPERATIONS',%s)
                                """,
                                (
                                    name.strip(),
                                    email.strip().lower(),
                                    password_hash,
                                    active
                                )
                            )

                            log_activity(
                                "USER_CREATED",
                                f"Operations user created: {email.strip().lower()}"
                            )

                            st.success(
                                f"Operations user '{name}' created successfully."
                            )

                            st.rerun()

        st.markdown("### User Directory")

        if not users:

            st.info("No users found.")

        else:

            for u in users:

                role = u.get("role", "UNKNOWN")
                is_active = bool(u.get("active"))

                if role == "ADMIN":
                    role_badge = "ADMINISTRATOR"
                else:
                    role_badge = "OPERATIONS"

                status = "Active" if is_active else "Inactive"

                with st.container(border=True):

                    left, middle, right = st.columns(
                        [4, 2, 2]
                    )

                    with left:

                        st.markdown(
                            f"**{u.get('name', 'Unnamed User')}**"
                        )

                        st.caption(
                            f"{u.get('email', '')}"
                        )

                        st.caption(
                            f"Role: {role_badge}"
                        )

                    with middle:

                        st.markdown(
                            f"**Status:** {status}"
                        )

                        st.caption(
                            f"Created: {u.get('created_at', '')}"
                        )

                    with right:

                        # Admin account should not be deactivated
                        # from this interface.
                        if role != "ADMIN":

                            new_status = (
                                "Inactive"
                                if is_active
                                else "Active"
                            )

                            if st.button(
                                new_status,
                                key=f"toggle_user_{u['id']}",
                                use_container_width=True
                            ):

                                execute(
                                    """
                                    UPDATE users
                                    SET active=%s
                                    WHERE id=%s
                                    """,
                                    (
                                        not is_active,
                                        u["id"]
                                    )
                                )

                                log_activity(
                                    "USER_STATUS_CHANGED",
                                    f"{u['email']} set to {new_status}"
                                )

                                st.rerun()

                            if st.button(
                                "Reset Password",
                                key=f"reset_password_{u['id']}",
                                use_container_width=True
                            ):

                                temporary_password = "Temp@12345"

                                password_hash = bcrypt.hashpw(
                                    temporary_password.encode(),
                                    bcrypt.gensalt()
                                ).decode()

                                execute(
                                    """
                                    UPDATE users
                                    SET password_hash=%s
                                    WHERE id=%s
                                    """,
                                    (
                                        password_hash,
                                        u["id"]
                                    )
                                )

                                log_activity(
                                    "PASSWORD_RESET",
                                    f"Temporary password reset for {u['email']}"
                                )

                                st.success(
                                    f"Temporary password: {temporary_password}"
                                )

    # ============================================================
    # FLEET MANAGEMENT
    # ============================================================

    with tab_fleet:

        st.markdown("### Fleet Management")

        st.caption(
            "Register vehicles and assign them to Operations users."
        )

        operations_users = query(
            """
            SELECT id, name, email
            FROM users
            WHERE role='OPERATIONS'
            AND active=TRUE
            ORDER BY name
            """
        )

        # --------------------------------------------------------
        # ADD VEHICLE
        # --------------------------------------------------------

        with st.expander(
            "➕ Register New Vehicle",
            expanded=False
        ):

            with st.form("register_vehicle"):

                col1, col2 = st.columns(2)

                with col1:

                    vehicle_code = st.text_input(
                        "Vehicle Code",
                        placeholder="e.g. VH-002"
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

                register = st.form_submit_button(
                    "Register Vehicle",
                    type="primary",
                    use_container_width=True
                )

                if register:

                    if not vehicle_code.strip():

                        st.error(
                            "Please enter a vehicle code."
                        )

                    else:

                        existing_vehicle = query(
                            """
                            SELECT id
                            FROM vehicles
                            WHERE vehicle_code=%s
                            """,
                            (vehicle_code.strip(),)
                        )

                        if existing_vehicle:

                            st.error(
                                "This vehicle code already exists."
                            )

                        else:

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
                                VALUES(%s,%s,%s,%s,%s,%s,'Active',%s)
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

                            log_activity(
                                "VEHICLE_CREATED",
                                f"Vehicle {vehicle_code.strip().upper()} registered"
                            )

                            st.success(
                                f"Vehicle {vehicle_code.strip().upper()} registered successfully."
                            )

                            st.rerun()

        # --------------------------------------------------------
        # FLEET DIRECTORY
        # --------------------------------------------------------

        st.markdown("### Fleet Directory")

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

        if not fleet:

            st.info("No vehicles registered.")

        else:

            for v in fleet:

                fuel = v.get("fuel_type", "DIESEL")
                status = v.get("status", "Active")

                if fuel == "ELECTRIC":
                    fuel_label = "⚡ ELECTRIC"
                elif fuel == "PETROL":
                    fuel_label = "⛽ PETROL"
                else:
                    fuel_label = "🛢️ DIESEL"

                assigned_name = (
                    v.get("assigned_user_name")
                    or "Unassigned"
                )

                with st.container(border=True):

                    col1, col2, col3, col4 = st.columns(
                        [2, 2, 2, 2]
                    )

                    with col1:

                        st.markdown(
                            f"**{v.get('vehicle_code')}**"
                        )

                        st.caption(
                            v.get("vehicle_type", "")
                        )

                        st.markdown(
                            fuel_label
                        )

                    with col2:

                        st.markdown(
                            f"**Capacity**  \n"
                            f"{float(v.get('capacity_kg') or 0):,.0f} kg"
                        )

                        st.caption(
                            f"Range: {float(v.get('max_range_km') or 0):,.0f} km"
                        )

                    with col3:

                        if fuel == "ELECTRIC":
                            st.markdown(
                                "**Efficiency**  \n"
                                f"{float(v.get('fuel_efficiency_km_per_l') or 0):.1f} km/l equivalent"
                            )
                        else:
                            st.markdown(
                                "**Efficiency**  \n"
                                f"{float(v.get('fuel_efficiency_km_per_l') or 0):.1f} km/l"
                            )

                        st.caption(
                            f"Status: {status}"
                        )

                    with col4:

                        st.markdown(
                            "**Assigned Operator**"
                        )

                        st.caption(
                            assigned_name
                        )

                        # Assignment control
                        assignment_options = {
                            "Unassigned": None
                        }

                        for op in operations_users:

                            assignment_options[
                                f"{op['name']} • {op['email']}"
                            ] = op["id"]

                        current_id = v.get(
                            "assigned_user_id"
                        )

                        current_label = "Unassigned"

                        for label, operator_id in assignment_options.items():

                            if operator_id == current_id:

                                current_label = label
                                break

                        selected_assignment = st.selectbox(
                            "Assign",
                            list(assignment_options.keys()),
                            index=list(
                                assignment_options.keys()
                            ).index(current_label),
                            key=f"assign_vehicle_{v['id']}",
                            label_visibility="collapsed"
                        )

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
                                f"{v['vehicle_code']} assigned to {selected_assignment}"
                            )

                            st.success(
                                "Vehicle assignment updated."
                            )

                            st.rerun()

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
                                f"{v['vehicle_code']} set to {new_status}"
                            )

                            st.rerun()

    # ============================================================
    # SYSTEM SETTINGS
    # ============================================================

    with tab_settings:

        st.markdown("### Sustainability & Route Settings")

        settings = query(
            """
            SELECT setting_key, setting_value
            FROM system_settings
            """
        )

        settings_map = {
            s["setting_key"]: s["setting_value"]
            for s in settings
        }

        current_efficiency = float(
            settings_map.get(
                "default_fuel_efficiency_km_per_l",
                15
            )
        )

        current_co2 = float(
            settings_map.get(
                "co2_kg_per_litre",
                2.31
            )
        )

        with st.form("system_settings_form"):

            col1, col2 = st.columns(2)

            with col1:

                default_efficiency = st.number_input(
                    "Default Fuel Efficiency (km/l)",
                    min_value=0.1,
                    value=current_efficiency,
                    step=0.5
                )

            with col2:

                co2_factor = st.number_input(
                    "CO₂ Emission Factor (kg/litre)",
                    min_value=0.0,
                    value=current_co2,
                    step=0.01
                )

            save_settings = st.form_submit_button(
                "Save System Settings",
                type="primary",
                use_container_width=True
            )

            if save_settings:

                execute(
                    """
                    INSERT INTO system_settings
                    (setting_key, setting_value)
                    VALUES(%s,%s)
                    ON DUPLICATE KEY UPDATE
                    setting_value=VALUES(setting_value)
                    """,
                    (
                        "default_fuel_efficiency_km_per_l",
                        str(default_efficiency)
                    )
                )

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

                log_activity(
                    "SYSTEM_SETTINGS_UPDATED",
                    "Sustainability settings updated"
                )

                st.success(
                    "System settings saved successfully."
                )

                st.rerun()

        st.info(
            "These values are used as defaults by the sustainability "
            "calculation module. Individual vehicles can have their "
            "own efficiency values."
        )

    # ============================================================
    # ACTIVITY LOG
    # ============================================================

    with tab_activity:

        st.markdown("### System Activity")

        st.caption(
            "Recent administrative and operational actions."
        )

        logs = query(
            """
            SELECT
                a.*,
                u.name AS user_name,
                u.email AS user_email
            FROM activity_logs a
            LEFT JOIN users u
                ON a.user_id = u.id
            ORDER BY a.created_at DESC
            LIMIT 100
            """
        )

        if not logs:

            st.info("No activity has been recorded yet.")

        else:

            for log in logs:

                action = log.get(
                    "action",
                    "ACTIVITY"
                )

                description = log.get(
                    "description",
                    ""
                )

                user_name = (
                    log.get("user_name")
                    or "System"
                )

                timestamp = log.get(
                    "created_at",
                    ""
                )

                with st.container(border=True):

                    col1, col2 = st.columns(
                        [2, 5]
                    )

                    with col1:

                        st.markdown(
                            f"**{action}**"
                        )

                        st.caption(
                            str(timestamp)
                        )

                    with col2:

                        st.markdown(
                            description
                        )

                        st.caption(
                            f"Performed by: {user_name}"
                        )