import html

import streamlit as st
from auth.auth import logout
from database.db import query
from ui.styles import icon, icon_uri, _html

# Icon shown next to each menu item (names come from ui/styles.py).
NAV_ICONS = {
    "Dashboard": "dashboard",
    "Deliveries": "database",
    "Route Optimization": "route",
    "Interactive Map": "map",
    "Sustainability Analytics": "leaf",
    "Reports": "file",
    "User Management": "users",
    "Fleet Management": "truck",
    "System Settings": "sliders",
    "Activity Log": "activity",
    "Access Requests": "user-plus",
}

NAV_KEY = "nav_page"   # session-state key of the menu (used by quick-action buttons)


def go_to(page_name):
    """on_click callback: jump to another page from a button."""
    st.session_state[NAV_KEY] = page_name


def _initials(name):
    parts = [p for p in str(name or "?").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def render_sidebar():

    u = st.session_state.user

    with st.sidebar:

        # -------------------------------------------------
        # BRAND
        # -------------------------------------------------
        st.markdown(
            _html(
                f'<div class="sb-brand"><div class="sb-logo">{icon("leaf", 20)}</div>'
                '<div><div class="sb-name">EcoRoute</div>'
                '<div class="sb-tag">Sustainable Delivery Intelligence</div></div></div>'
            ),
            unsafe_allow_html=True
        )

        # -------------------------------------------------
        # USER CHIP
        # -------------------------------------------------
        st.markdown(
            _html(
                f'<div class="sb-user"><div class="sb-avatar">{html.escape(_initials(u["name"]))}</div>'
                f'<div><div class="sb-uname">{html.escape(str(u["name"]))}</div>'
                f'<div class="sb-urole">{html.escape(str(u["role"]))}</div></div></div>'
            ),
            unsafe_allow_html=True
        )

        # -------------------------------------------------
        # ROLE-BASED NAVIGATION
        # -------------------------------------------------
        if u["role"] == "ADMIN":

            st.markdown(
                '<div class="sidebar-section-title">ADMINISTRATOR</div>',
                unsafe_allow_html=True
            )

            opts = [
                "Dashboard",
                "User Management",
                "Fleet Management",
                "System Settings",
                "Activity Log",
                "Access Requests"
            ]

        else:

            st.markdown(
                '<div class="sidebar-section-title">OPERATIONS</div>',
                unsafe_allow_html=True
            )

            opts = [
                "Dashboard",
                "Deliveries",
                "Route Optimization",
                "Interactive Map",
                "Sustainability Analytics",
                "Reports"
            ]

        # -------------------------------------------------
        # MENU ICONS
        # One CSS rule per menu item (n-th label gets n-th icon).
        # -------------------------------------------------
        rules = "".join(
            'section[data-testid="stSidebar"] [data-testid="stRadio"] '
            f'label:nth-of-type({i}):before{{'
            f'-webkit-mask-image:url("{icon_uri(NAV_ICONS.get(name, "dashboard"))}");'
            f'mask-image:url("{icon_uri(NAV_ICONS.get(name, "dashboard"))}");}}'
            for i, name in enumerate(opts, 1)
        )
        st.markdown(f"<style>{rules}</style>", unsafe_allow_html=True)

        # -------------------------------------------------
        # ADMIN ALERTS
        # -------------------------------------------------
        if u["role"] == "ADMIN":
            try:
                pending = query("SELECT COUNT(*) AS total FROM access_requests WHERE status='PENDING'")[0]["total"]
                unread = query("SELECT COUNT(*) AS total FROM notifications WHERE recipient_role='ADMIN' AND is_read=FALSE")[0]["total"]
                if pending:
                    st.warning(f"{pending} new access request(s) require your attention.")
                if unread:
                    st.caption(f"{unread} unread in-app notification(s)")
            except Exception:
                pass

        # -------------------------------------------------
        # NAVIGATION
        # -------------------------------------------------
        page = st.radio(
            "Workspace",
            opts,
            key=NAV_KEY,
            label_visibility="collapsed"
        )

        # -------------------------------------------------
        # SIGN OUT
        # -------------------------------------------------
        st.divider()

        if st.button(
            "Sign out",
            use_container_width=True
        ):
            logout()

        st.caption("Map data © OpenStreetMap contributors")

    return page
