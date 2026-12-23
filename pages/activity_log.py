import streamlit as st

from database.db import query


def render_activity_log():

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
        '<div class="hero">Activity Log</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Monitor important actions performed within the "
        "EcoRoute application."
    )

    # ============================================================
    # LOAD ACTIVITY LOG
    # ============================================================

    try:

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
            LIMIT 200
            """
        )

    except Exception as e:

        st.error(
            f"Unable to load activity logs: {e}"
        )
        return

    # ============================================================
    # SUMMARY
    # ============================================================

    total_activities = len(logs)

    admin_activities = sum(
        1
        for log in logs
        if log.get("user_id") == user.get("id")
    )

    c1, c2 = st.columns(2)

    with c1:
        st.metric(
            "Recent Activities",
            total_activities
        )

    with c2:
        st.metric(
            "Your Activities",
            admin_activities
        )

    st.divider()

    # ============================================================
    # FILTERS
    # ============================================================

    st.markdown("### Activity History")

    col1, col2 = st.columns(2)

    with col1:

        action_options = ["All"]

        action_values = sorted(
            {
                str(log.get("action"))
                for log in logs
                if log.get("action")
            }
        )

        action_options.extend(
            action_values
        )

        selected_action = st.selectbox(
            "Filter by Action",
            action_options
        )

    with col2:

        user_options = ["All"]

        user_values = sorted(
            {
                str(log.get("user_name"))
                for log in logs
                if log.get("user_name")
            }
        )

        user_options.extend(
            user_values
        )

        selected_user = st.selectbox(
            "Filter by User",
            user_options
        )

    # ============================================================
    # APPLY FILTERS
    # ============================================================

    filtered_logs = logs

    if selected_action != "All":

        filtered_logs = [
            log
            for log in filtered_logs
            if str(log.get("action"))
            == selected_action
        ]

    if selected_user != "All":

        filtered_logs = [
            log
            for log in filtered_logs
            if str(log.get("user_name"))
            == selected_user
        ]

    # ============================================================
    # DISPLAY LOGS
    # ============================================================

    if not filtered_logs:

        st.info(
            "No activity records match the selected filters."
        )

        return

    for log in filtered_logs:

        action = log.get(
            "action",
            "UNKNOWN"
        )

        description = log.get(
            "description",
            ""
        )

        user_name = log.get(
            "user_name"
        ) or "System"

        user_email = log.get(
            "user_email"
        ) or ""

        created_at = log.get(
            "created_at",
            ""
        )

        with st.container(border=True):

            col1, col2, col3 = st.columns(
                [2, 4, 2]
            )

            # ----------------------------------------------------
            # ACTION
            # ----------------------------------------------------

            with col1:

                st.markdown(
                    f"**{action}**"
                )

            # ----------------------------------------------------
            # DETAILS
            # ----------------------------------------------------

            with col2:

                st.markdown(
                    f"**{description}**"
                )

                st.caption(
                    f"{user_name}"
                    + (
                        f" • {user_email}"
                        if user_email
                        else ""
                    )
                )

            # ----------------------------------------------------
            # TIMESTAMP
            # ----------------------------------------------------

            with col3:

                st.caption(
                    str(created_at)
                )