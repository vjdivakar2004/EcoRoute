import streamlit as st
from auth.auth import authenticate, log_activity
from pages.request_access import render_request_access
from ui.styles import icon, _html


def auth_side_panel(headline, lead, features):
    """Dark brand panel shown on the left of the login / request-access pages."""
    feats = "".join(
        f'<div class="auth-feat"><div class="auth-feat-ico">{icon(ico, 18)}</div>'
        f'<div><div class="auth-feat-t">{title}</div>'
        f'<div class="auth-feat-d">{text}</div></div></div>'
        for ico, title, text in features
    )
    st.markdown(
        _html(
            '<div class="auth-panel"><div>'
            f'<div class="auth-brand"><div class="sb-logo">{icon("leaf", 20)}</div>'
            '<div class="sb-name">EcoRoute</div></div>'
            f'<div class="auth-headline">{headline}</div>'
            f'<div class="auth-lead">{lead}</div>'
            f'<div class="auth-feats">{feats}</div></div>'
            '<div class="auth-foot">MCA Major Project &middot; Map data &copy; OpenStreetMap contributors</div>'
            '</div>'
        ),
        unsafe_allow_html=True
    )


def auth_page_width():
    """Narrower, vertically-centred layout for the public pages."""
    st.markdown(
        "<style>.main .block-container,[data-testid='stMainBlockContainer']"
        "{max-width:1120px;padding-top:4vh;}</style>",
        unsafe_allow_html=True
    )


def render_login():
    if st.session_state.get("show_request_access"):
        render_request_access()
        return

    auth_page_width()

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        auth_side_panel(
            "Smarter routes.<br>Lower emissions.",
            "A logistics operations platform that plans multi-stop delivery "
            "routes and measures the fuel, cost and CO₂ saved.",
            [
                ("route", "Vehicle-aware optimization",
                 "Google OR-Tools routing that respects vehicle capacity and range."),
                ("leaf", "Load-aware CO₂ model",
                 "Petrol, diesel and electric vehicles compared on real payload."),
                ("shield", "Role-based access",
                 "Administrator and operations workspaces with a full audit trail."),
            ]
        )

    with right:
        st.markdown(
            _html(
                '<div class="auth-form-head">'
                '<div class="eyebrow">Logistics operations platform</div>'
                '<div class="auth-form-title">Welcome back</div>'
                '<div class="auth-form-sub">Sign in to your EcoRoute workspace.</div></div>'
            ),
            unsafe_allow_html=True
        )

        with st.form("login"):
            e = st.text_input("Email address", placeholder="name@company.com")
            p = st.text_input("Password", type="password", placeholder="Enter your password")
            ok = st.form_submit_button("Sign in", use_container_width=True, type="primary")

        if ok:
            try:
                u = authenticate(e, p) if e and p else None
                if u:
                    st.session_state.authenticated = True
                    st.session_state.user = u
                    log_activity("LOGIN", "Successful login")
                    st.rerun()
                else:
                    st.error("Invalid credentials or inactive account.")
            except Exception:
                st.error("Database connection is unavailable. Configure your .env and initialize MySQL.")

        st.markdown('<div class="auth-or">Don’t have an account yet?</div>', unsafe_allow_html=True)

        if st.button("Request access", use_container_width=True):
            st.session_state["show_request_access"] = True
            st.rerun()
