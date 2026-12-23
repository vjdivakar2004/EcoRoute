import bcrypt
from services.passwords import generate_temp_password
import streamlit as st

from database.db import query, execute, archive_and_remove_user
from auth.auth import log_activity


def render_user_management():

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
        '<div class="hero">User Management</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Create and manage Operations users, account status and "
        "temporary passwords."
    )

    # ============================================================
    # LOAD USERS
    # ============================================================

    try:

        users = query(
            """
            SELECT *
            FROM users
            ORDER BY created_at DESC
            """
        )

    except Exception as e:

        st.error(
            f"Unable to load user data: {e}"
        )
        return

    # ============================================================
    # SUMMARY
    # ============================================================

    active_users = sum(
        1
        for u in users
        if u.get("active")
    )

    operations_users = sum(
        1
        for u in users
        if u.get("role") == "OPERATIONS"
    )

    admin_users = sum(
        1
        for u in users
        if u.get("role") == "ADMIN"
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Total Users",
            len(users)
        )

    with c2:
        st.metric(
            "Active Users",
            active_users
        )

    with c3:
        st.metric(
            "Operations Users",
            operations_users
        )

    with c4:
        st.metric(
            "Administrators",
            admin_users
        )

    st.divider()

    # ============================================================
    # CREATE OPERATIONS USER
    # ============================================================

    st.markdown("### Create Operations User")

    st.caption(
        "Create an account for a staff member who will use the "
        "delivery and route optimization workspace."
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

                # ------------------------------------------------
                # VALIDATION
                # ------------------------------------------------

                if not name.strip():

                    st.error(
                        "Please enter the user's name."
                    )

                elif not email.strip():

                    st.error(
                        "Please enter an email address."
                    )

                elif not password:

                    st.error(
                        "Please enter a temporary password."
                    )

                else:

                    # --------------------------------------------
                    # CHECK DUPLICATE EMAIL
                    # --------------------------------------------

                    existing = query(
                        """
                        SELECT id
                        FROM users
                        WHERE email=%s
                        """,
                        (
                            email.strip().lower(),
                        )
                    )

                    if existing:

                        st.error(
                            "A user with this email already exists."
                        )

                    else:

                        # ----------------------------------------
                        # HASH PASSWORD
                        # ----------------------------------------

                        password_hash = bcrypt.hashpw(
                            password.encode(),
                            bcrypt.gensalt()
                        ).decode()

                        # ----------------------------------------
                        # INSERT USER
                        # ----------------------------------------

                        execute(
                            """
                            INSERT INTO users
                            (
                                name,
                                email,
                                password_hash,
                                role,
                                active,
                                must_change_password
                            )
                            VALUES(%s,%s,%s,'OPERATIONS',%s,TRUE)
                            """,
                            (
                                name.strip(),
                                email.strip().lower(),
                                password_hash,
                                active
                            )
                        )

                        # ----------------------------------------
                        # ACTIVITY LOG
                        # ----------------------------------------

                        log_activity(
                            "USER_CREATED",
                            f"Operations user created: "
                            f"{email.strip().lower()}"
                        )

                        st.success(
                            f"Operations user '{name}' "
                            "created successfully."
                        )

                        st.rerun()

    # ============================================================
    # USER DIRECTORY
    # ============================================================

    st.markdown("### User Directory")

    st.caption(
        "View account status and manage Operations user access."
    )

    if not users:

        st.info(
            "No users found."
        )

        return

    # ============================================================
    # SEARCH USERS BY EMAIL OR NAME
    # ============================================================

    search_term = st.text_input(
        "Search users by email or name",
        placeholder="e.g. person@example.com",
        key="user_management_search"
    ).strip().lower()

    visible_users = [
        u for u in users
        if not search_term
        or search_term in str(u.get("email", "")).lower()
        or search_term in str(u.get("name", "")).lower()
    ]

    st.caption(f"Showing {len(visible_users)} of {len(users)} user accounts.")

    # ============================================================
    # USER CARDS
    # ============================================================

    for u in visible_users:

        role = u.get(
            "role",
            "UNKNOWN"
        )

        is_active = bool(
            u.get("active")
        )

        if role == "ADMIN":
            role_badge = "ADMINISTRATOR"
        else:
            role_badge = "OPERATIONS"

        status = (
            "Active"
            if is_active
            else "Inactive"
        )

        with st.container(border=True):

            left, middle, right = st.columns(
                [4, 2, 2]
            )

            # ----------------------------------------------------
            # USER INFORMATION
            # ----------------------------------------------------

            with left:

                st.markdown(
                    f"**{u.get('name', 'Unnamed User')}**"
                )

                st.caption(
                    u.get(
                        "email",
                        ""
                    )
                )

                st.caption(
                    f"Role: {role_badge}"
                )

            # ----------------------------------------------------
            # STATUS
            # ----------------------------------------------------

            with middle:

                st.markdown(
                    f"**Status:** {status}"
                )

                st.caption(
                    f"Created: "
                    f"{u.get('created_at', '')}"
                )

            # ----------------------------------------------------
            # ACTIONS
            # ----------------------------------------------------

            with right:

                # Admin account cannot be deactivated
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
                            f"{u['email']} "
                            f"set to {new_status}"
                        )

                        st.rerun()

                    if st.button(
                        "Reset Password",
                        key=f"reset_password_{u['id']}",
                        use_container_width=True
                    ):

                        temporary_password = generate_temp_password()

                        password_hash = bcrypt.hashpw(
                            temporary_password.encode(),
                            bcrypt.gensalt()
                        ).decode()

                        execute(
                            """
                            UPDATE users
                            SET password_hash=%s,
                                must_change_password=TRUE
                            WHERE id=%s
                            """,
                            (
                                password_hash,
                                u["id"]
                            )
                        )

                        log_activity(
                            "PASSWORD_RESET",
                            f"Temporary password reset "
                            f"for {u['email']}"
                        )

                        st.success(
                            f"Temporary password: "
                            f"{temporary_password}"
                        )
                    st.divider()
                    with st.form(f"remove_user_form_{u['id']}"):
                        st.warning(
                            "Remove this account to release its email address for reuse. "
                            "The account will be archived and its vehicle assignment cleared."
                        )
                        confirm_remove = st.checkbox(
                            f"I confirm removal of {u.get('email', '')}",
                            key=f"confirm_remove_user_{u['id']}"
                        )
                        remove_user = st.form_submit_button(
                            "Archive & Remove User",
                            type="secondary",
                            use_container_width=True
                        )
                        if remove_user:
                            if not confirm_remove:
                                st.error("Please confirm the removal first.")
                            else:
                                try:
                                    removed = archive_and_remove_user(
                                        u["id"],
                                        user.get("id")
                                    )
                                    log_activity(
                                        "USER_ARCHIVED_AND_REMOVED",
                                        f"Removed account {removed['email']}; email released for reuse."
                                    )
                                    st.success(
                                        f"Removed {removed['name']} ({removed['email']}). "
                                        "The email address can now be assigned to another user."
                                    )
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Could not remove user: {e}")

