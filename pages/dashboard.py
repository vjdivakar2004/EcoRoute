import streamlit as st
from database.db import query, mark_notification_read
from ui.styles import kpi, page_header, section_title, pipeline, empty_state
from ui.layout import go_to


def render_dashboard():
    user = st.session_state.get("user") or {}
    is_admin = user.get("role") == "ADMIN"

    first_name = str(user.get("name", "")).split(" ")[0] or "there"

    page_header(
        "ADMINISTRATION OVERVIEW" if is_admin else "OPERATIONS OVERVIEW",
        f"Welcome back, {first_name}" if first_name != "there" else "Welcome back",
        "Monitor datasets, delivery activity and route optimization results."
    )

    # ------------------------------------------------------------------
    # DATA
    # ------------------------------------------------------------------
    try:
        ds = query("SELECT COUNT(*) AS c FROM datasets")[0]["c"]
        dl = query("SELECT COUNT(*) AS c FROM delivery_locations")[0]["c"]
        vh = query("SELECT COUNT(*) AS c FROM vehicles WHERE status='Active'")[0]["c"]
        runs = query("SELECT COUNT(*) AS c FROM route_results")[0]["c"]
        rr = query("SELECT * FROM route_results ORDER BY created_at DESC LIMIT 1")
    except Exception:
        ds = dl = vh = runs = 0
        rr = []
        st.warning("Connect MySQL to load operational data.")

    # ------------------------------------------------------------------
    # KPI ROW
    # ------------------------------------------------------------------
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        kpi("Datasets", ds, "database", "Saved delivery datasets")
    with k2:
        kpi("Delivery locations", dl, "pin", "Across all datasets", "blue")
    with k3:
        kpi("Active vehicles", vh, "truck", "Available for routing", "amber")
    with k4:
        kpi("Optimizations run", runs, "route", "Stored route results", "slate")

    # ------------------------------------------------------------------
    # QUICK ACTIONS
    # ------------------------------------------------------------------
    section_title("Quick actions")

    if is_admin:
        actions = [("Manage users", "User Management"),
                   ("Manage fleet", "Fleet Management"),
                   ("Review access requests", "Access Requests"),
                   ("View activity log", "Activity Log")]
    else:
        actions = [("Upload deliveries", "Deliveries"),
                   ("Optimize a route", "Route Optimization"),
                   ("Open route map", "Interactive Map"),
                   ("View reports", "Reports")]

    for col, (label, target) in zip(st.columns(4), actions):
        with col:
            st.button(label, key=f"qa_{target}", use_container_width=True,
                      on_click=go_to, args=(target,))

    # ------------------------------------------------------------------
    # ADMIN: ACCESS REQUESTS + NOTIFICATIONS
    # ------------------------------------------------------------------
    if is_admin:
        section_title("Access requests", "Requests submitted from the sign-in page.")
        try:
            rows = query("SELECT status, COUNT(*) AS total FROM access_requests GROUP BY status")
            counts = {r["status"]: r["total"] for r in rows}
            total = sum(counts.values())
            cols = st.columns(4)
            cols[0].metric("Total requests", total)
            cols[1].metric("Pending", counts.get("PENDING", 0))
            cols[2].metric("Approved", counts.get("APPROVED", 0))
            cols[3].metric("Rejected", counts.get("REJECTED", 0))
            pending = counts.get("PENDING", 0)
            if pending:
                st.warning(f"{pending} new access request(s) require your attention.")
                st.caption("Open **Access Requests** in the sidebar to review them.")

            section_title("Notifications", "Latest 10 in-app notifications.")
            notices = query("SELECT id,title,message,related_request_id,created_at,is_read FROM notifications WHERE recipient_role='ADMIN' ORDER BY created_at DESC LIMIT 10")
            if not notices:
                st.info("No notifications yet.")
            for notice in notices:
                with st.container(border=True):
                    c1, c2 = st.columns([5, 1])
                    c1.markdown(("🔵 **" if not notice["is_read"] else "**") + notice["title"] + "**")
                    c1.write(notice["message"])
                    c1.caption(str(notice["created_at"]))
                    if not notice["is_read"] and c2.button("Mark read", key=f"read_notice_{notice['id']}"):
                        mark_notification_read(notice["id"])
                        st.rerun()
        except Exception:
            st.info("Access request notifications will appear once the database tables are initialized.")

    # ------------------------------------------------------------------
    # LATEST OPTIMIZATION
    # ------------------------------------------------------------------
    section_title("Latest optimization", "The most recent route stored in the database.")
    if rr:
        r = rr[0]
        base_km = float(r["baseline_distance_km"])
        opt_km = float(r["optimized_distance_km"])
        co2_saved = float(r["baseline_co2_kg"]) - float(r["optimized_co2_kg"])
        pct = (base_km - opt_km) / base_km * 100 if base_km else 0.0

        a, b, c = st.columns(3)
        a.metric("Baseline distance", f"{base_km:.2f} km")
        # A shorter route is good news, so a negative change is shown in green.
        b.metric("Optimized distance", f"{opt_km:.2f} km", f"{-pct:+.1f}%",
                 delta_color="inverse")
        c.metric("CO₂ saved", f"{co2_saved:.2f} kg")
    else:
        empty_state(
            "No route has been optimized yet",
            "Upload a delivery dataset, choose a vehicle and generate your first optimized route.",
            "route"
        )

    # ------------------------------------------------------------------
    # HOW IT WORKS
    # ------------------------------------------------------------------
    section_title("How EcoRoute works")
    pipeline([
        ("Upload & validate", "CSV or saved MySQL data is checked for valid coordinates."),
        ("Measure distance", "Geodesic distances are calculated for every pair of stops."),
        ("Optimize", "Google OR-Tools finds the best route within capacity and range."),
        ("Report impact", "Fuel, cost and CO₂ savings are compared against baselines."),
    ])
