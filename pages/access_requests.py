import streamlit as st
from database.db import query, update_access_request, mark_notification_read, create_user_account
from services.passwords import generate_temp_password, password_problem
from auth.auth import log_activity
from services.email_service import send_access_decision_email


def render_access_requests():
    user = st.session_state.get("user")
    if not user or user.get("role") != "ADMIN":
        st.error("Access denied. Administrator privileges are required.")
        return

    st.markdown('<div class="eyebrow">ADMINISTRATION</div><div class="hero">Access Request Management</div>', unsafe_allow_html=True)
    st.write("Review requests from people who want to use EcoRoute.")

    # Result of the last decision (kept in session_state so it survives st.rerun()).
    notice = st.session_state.get("approval_notice")
    if notice:
        with st.container(border=True):
            if notice["sent"]:
                st.success(notice["message"])
            else:
                st.warning(notice["message"])
                if notice.get("password"):
                    st.markdown("**Share these sign-in details with the user yourself (shown only once):**")
                    st.code(f"Email: {notice['email']}\nTemporary password: {notice['password']}", language=None)
            if st.button("Dismiss", key="dismiss_approval_notice"):
                del st.session_state["approval_notice"]
                st.rerun()

    try:
        counts = query("SELECT status, COUNT(*) AS total FROM access_requests GROUP BY status")
        count_map = {r["status"]: r["total"] for r in counts}
        cols = st.columns(4)
        for col, label, key in zip(cols, ["Total requests", "Pending", "Approved", "Rejected"], ["TOTAL", "PENDING", "APPROVED", "REJECTED"]):
            if key == "TOTAL":
                total = sum(count_map.values())
            else:
                total = count_map.get(key, 0)
            col.metric(label, total)
        st.divider()
        filter_label = st.selectbox("Filter requests", ["All", "Pending", "Approved", "Rejected"])
        if filter_label == "All":
            requests = query("SELECT ar.*, u.name AS reviewer_name FROM access_requests ar LEFT JOIN users u ON u.id=ar.reviewed_by ORDER BY ar.created_at DESC")
        else:
            requests = query("SELECT ar.*, u.name AS reviewer_name FROM access_requests ar LEFT JOIN users u ON u.id=ar.reviewed_by WHERE ar.status=%s ORDER BY ar.created_at DESC", (filter_label.upper(),))
    except Exception:
        st.error("Unable to load access requests. Check the database connection and schema initialization.")
        return

    if not requests:
        st.info("No requests match this filter.")
        return

    for req in requests:
        status = req["status"]
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown(f"**{req['full_name']}** · {req['email']}")
                st.caption(f"Submitted: {req['created_at']} · Status: {status}")
                if req.get("organization"):
                    st.write(f"**Organization:** {req['organization']}")
                st.write(req["reason"])
                if req.get("decision_note"):
                    st.caption(f"Admin note: {req['decision_note']}")
            with right:
                st.write(":orange[Pending]" if status == "PENDING" else (":green[Approved]" if status == "APPROVED" else ":red[Rejected]"))
            if status == "PENDING":
                with st.form(f"review_request_{req['id']}"):
                    note = st.text_input("Optional note for applicant", key=f"note_{req['id']}", max_chars=500)
                    manual_password = st.text_input(
                        "Temporary password (only used when approving)",
                        type="password",
                        key=f"pw_{req['id']}",
                        placeholder="Leave blank to generate a secure one automatically",
                        help="The user must change it at first sign-in."
                    )
                    approve_col, reject_col = st.columns(2)
                    approve = approve_col.form_submit_button("Approve", type="primary", use_container_width=True)
                    reject = reject_col.form_submit_button("Reject", use_container_width=True)
                if approve or reject:
                    decision = "APPROVED" if approve else "REJECTED"
                    temp_password = None
                    try:
                        if approve:
                            email_lc = req["email"].strip().lower()
                            if query("SELECT id FROM users WHERE email=%s LIMIT 1", (email_lc,)):
                                st.error("An account with this email already exists. Remove it first or reject this request.")
                                st.stop()
                            if manual_password:
                                problem = password_problem(manual_password)
                                if problem:
                                    st.error(problem)
                                    st.stop()
                                temp_password = manual_password
                            else:
                                temp_password = generate_temp_password()
                            # 1) mark the request as approved, 2) create the login account
                            updated = update_access_request(req["id"], decision, user["id"], note.strip() or None)
                            create_user_account(updated["full_name"], updated["email"], temp_password,
                                                role="OPERATIONS", must_change_password=True)
                            log_activity("USER_CREATED", f"{updated['email']} created from access request #{req['id']}")
                        else:
                            updated = update_access_request(req["id"], decision, user["id"], note.strip() or None)

                        log_activity("ACCESS_REQUEST_" + decision, f"{updated['email']} (request #{req['id']})")
                        sent, message = send_access_decision_email(
                            updated["email"], updated["full_name"], decision,
                            note.strip() or None, temp_password=temp_password
                        )
                        if approve:
                            st.session_state["approval_notice"] = {
                                "sent": sent,
                                "email": updated["email"],
                                # the password is only kept when the admin has to hand it over
                                "password": None if sent else temp_password,
                                "message": (f"Request approved and account created for {updated['email']}. {message}"
                                            if sent else
                                            f"Request approved and account created for {updated['email']}, but the email was not sent. {message}")
                            }
                        else:
                            st.session_state["approval_notice"] = {
                                "sent": sent, "email": updated["email"], "password": None,
                                "message": f"Request rejected. {message}"
                            }
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Unable to process request: {exc}")
