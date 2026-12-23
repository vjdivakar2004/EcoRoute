import bcrypt
import streamlit as st

from auth.auth import logout, log_activity
from database.db import execute
from services.passwords import password_problem
from ui.styles import _html, icon


def render_change_password():
    """Shown right after sign-in when the account still has a temporary password."""
    from pages.login import auth_side_panel, auth_page_width

    user = st.session_state.user
    auth_page_width()

    with st.sidebar:
        st.markdown(
            _html(
                f'<div class="sb-brand"><div class="sb-logo">{icon("leaf", 20)}</div>'
                '<div><div class="sb-name">EcoRoute</div>'
                '<div class="sb-tag">Sustainable Delivery Intelligence</div></div></div>'
            ),
            unsafe_allow_html=True
        )
        st.caption("Set a new password to unlock your workspace.")

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        auth_side_panel(
            "One last step<br>before you start.",
            "Your administrator gave you a temporary password. "
            "Choose your own so that only you know it.",
            [
                ("shield", "Private to you", "Passwords are stored encrypted. Nobody, including administrators, can read yours."),
                ("check", "Quick", "Set it once, then continue to your workspace."),
            ]
        )

    with right:
        st.markdown(
            _html(
                '<div class="auth-form-head"><div class="eyebrow">Account security</div>'
                '<div class="auth-form-title">Set a new password</div>'
                '<div class="auth-form-sub">Use at least 8 characters with an upper-case letter, '
                'a lower-case letter and a digit.</div></div>'
            ),
            unsafe_allow_html=True
        )

        with st.form("change_password"):
            current = st.text_input("Temporary password", type="password")
            new = st.text_input("New password", type="password")
            confirm = st.text_input("Confirm new password", type="password")
            ok = st.form_submit_button("Save password and continue", use_container_width=True, type="primary")

        if ok:
            stored = str(user.get("password_hash", ""))
            if not current or not new or not confirm:
                st.error("Please fill in all three fields.")
            elif not stored or not bcrypt.checkpw(current.encode(), stored.encode()):
                st.error("The temporary password is not correct.")
            elif new != confirm:
                st.error("The new passwords do not match.")
            elif new == current:
                st.error("Choose a password different from the temporary one.")
            elif password_problem(new):
                st.error(password_problem(new))
            else:
                try:
                    new_hash = bcrypt.hashpw(new.encode(), bcrypt.gensalt()).decode()
                    execute(
                        "UPDATE users SET password_hash=%s, must_change_password=FALSE WHERE id=%s",
                        (new_hash, user["id"])
                    )
                    user["password_hash"] = new_hash
                    user["must_change_password"] = False
                    st.session_state.user = user
                    log_activity("PASSWORD_CHANGED", "User set a new password")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not update the password: {exc}")

        if st.button("Sign out", use_container_width=True):
            logout()
