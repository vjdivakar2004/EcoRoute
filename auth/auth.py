import bcrypt, streamlit as st
from database.db import query,execute
def authenticate(email,password):
    rows=query("SELECT * FROM users WHERE email=%s AND active=TRUE",(email.strip().lower(),))
    return rows[0] if rows and bcrypt.checkpw(password.encode(),rows[0]["password_hash"].encode()) else None
def logout(): st.session_state.authenticated=False;st.session_state.user=None;st.rerun()
def log_activity(action,description):
    u=st.session_state.get("user"); execute("INSERT INTO activity_logs(user_id,action,description) VALUES(%s,%s,%s)",(u["id"] if u else None,action,description))
