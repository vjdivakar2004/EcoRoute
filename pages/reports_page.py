import streamlit as st
from reports.export import dataframe, xlsx
from ui.styles import kpi, page_header, section_title, empty_state


def render_reports():
    page_header(
        "REPORTING",
        "Route reports",
        "Review the metrics of the latest optimization and download them for your records."
    )

    if "route" not in st.session_state:
        empty_state(
            "No report available yet",
            "Run a route optimization first. A downloadable report will be generated here.",
            "file"
        )
        return

    m = st.session_state.route["metrics"]

    c1, c2, c3 = st.columns(3)
    with c1:
        kpi("Distance saving", f"{m['distance_pct']:.1f}%", "route", f"{m['distance_saved']:.2f} km saved")
    with c2:
        kpi("Fuel saving", f"{m['fuel_pct']:.1f}%", "fuel", f"{m['fuel_saved']:.2f} L saved", "amber")
    with c3:
        kpi("CO₂ saving", f"{m['co2_pct']:.1f}%", "leaf", f"{m['co2_saved']:.2f} kg saved", "blue")

    section_title("Metrics table")
    st.dataframe(dataframe(m), use_container_width=True, hide_index=True)

    st.download_button(
        "Download Excel report",
        xlsx(m),
        "ecoroute_report.xlsx",
        use_container_width=True,
        type="primary"
    )

    baseline_table = st.session_state.route.get("baseline_table")
    if baseline_table is not None:
        section_title("Baseline comparison", "Dataset order vs nearest neighbour vs OR-Tools.")
        st.dataframe(baseline_table, use_container_width=True, hide_index=True)
