import re
import streamlit as st
from database.db import query, submit_access_request
from ui.styles import _html


def render_request_access():
    # imported here to avoid a circular import with pages/login.py
    from pages.login import auth_side_panel, auth_page_width

    auth_page_width()

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        auth_side_panel(
            "Request your<br>EcoRoute account.",
            "Accounts are created by an administrator so that every user, "
            "vehicle and route can be traced.",
            [
                ("upload", "1. Submit your details",
                 "Tell us who you are and why you need access."),
                ("shield", "2. Administrator review",
                 "Your request is reviewed and approved by an administrator."),
                ("check", "3. Start optimizing",
                 "Once approved, sign in and plan your first route."),
            ]
        )

    with right:
        st.markdown(
            _html(
                '<div class="auth-form-head"><div class="eyebrow">EcoRoute account access</div>'
                '<div class="auth-form-title">Request access</div>'
                '<div class="auth-form-sub">Submit your details for administrator review. '
                'An account is not created until access has been approved and arranged.</div></div>'
            ),
            unsafe_allow_html=True
        )

        with st.form("ecoroute_request_access", clear_on_submit=True):
            full_name = st.text_input("Full name", max_chars=120)
            email = st.text_input("Work email address", max_chars=190)
            organization = st.text_input("Organization / company (optional)", max_chars=180)
            reason = st.text_area("Why do you need EcoRoute access?", max_chars=2000)
            submitted = st.form_submit_button("Submit access request", use_container_width=True, type="primary")

        if submitted:
            name = full_name.strip()
            email_clean = email.strip().lower()
            reason_clean = reason.strip()
            if not name or not email_clean or not reason_clean:
                st.error("Please complete your name, email address, and reason for requesting access.")
            elif not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email_clean):
                st.error("Enter a valid email address.")
            else:
                try:
                    if query("SELECT id FROM users WHERE email=%s LIMIT 1", (email_clean,)):
                        st.error("An account already exists for this email. Please use Sign In or contact the administrator.")
                    else:
                        previous = query("SELECT id,status FROM access_requests WHERE email=%s AND status='PENDING' LIMIT 1", (email_clean,))
                        if previous:
                            st.info("You already have a pending request for this email address.")
                        else:
                            submit_access_request(name, email_clean, organization.strip(), reason_clean)
                            st.success("Your access request has been submitted. The administrator will review it.")
                except Exception:
                    st.error("We couldn't submit your request because the database is unavailable. Please try again later.")

        if st.button("← Back to sign in", use_container_width=True):
            st.session_state["show_request_access"] = False
            st.rerun()
