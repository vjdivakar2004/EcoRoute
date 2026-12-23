import streamlit as st

from database.db import init_db
from ui.styles import inject_css, footer
from ui.layout import render_sidebar

from pages.login import render_login
from pages.change_password import render_change_password
from pages.dashboard import render_dashboard
from pages.deliveries import render_deliveries
from pages.optimize import render_optimize
from pages.map_page import render_map_page
from pages.analytics_page import render_analytics
from pages.reports_page import render_reports

# Admin modules
from pages.user_management import render_user_management
from pages.fleet_management import render_fleet_management
from pages.system_settings import render_system_settings
from pages.activity_log import render_activity_log
from pages.access_requests import render_access_requests


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="EcoRoute | Sustainable Delivery Intelligence",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# INITIALIZATION
# ============================================================

inject_css()
init_db()


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "user" not in st.session_state:
    st.session_state.user = None


# ============================================================
# LOGIN SCREEN
# ============================================================

if not st.session_state.authenticated:

    st.markdown(
        """
        <style>
            section[data-testid="stSidebar"] {
                display: none !important;
            }

            button[data-testid="stBaseButton-headerNoPadding"] {
                display: none !important;
            }
        </style>
        """,
        unsafe_allow_html=True
    )

    render_login()
    st.stop()


# ============================================================
# FORCED PASSWORD CHANGE (temporary password from an administrator)
# ============================================================

if st.session_state.user.get("must_change_password"):
    render_change_password()
    st.stop()


# ============================================================
# CUSTOM SIDEBAR
# ============================================================

page = render_sidebar()


# ============================================================
# PAGE ROUTING
# ============================================================

pages = {

    # Common
    "Dashboard": render_dashboard,

    # Operations User
    "Deliveries": render_deliveries,
    "Route Optimization": render_optimize,
    "Interactive Map": render_map_page,
    "Sustainability Analytics": render_analytics,
    "Reports": render_reports,

    # Administrator
    "User Management": render_user_management,
    "Fleet Management": render_fleet_management,
    "System Settings": render_system_settings,
    "Activity Log": render_activity_log,
    "Access Requests": render_access_requests,
}


# ============================================================
# RENDER SELECTED PAGE
# ============================================================

pages.get(
    page,
    render_dashboard
)()

footer()