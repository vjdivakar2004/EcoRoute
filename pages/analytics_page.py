import streamlit as st, pandas as pd
from ui.styles import kpi, page_header, section_title, empty_state


def _chart(title, base, opt):
    """One small before/after bar chart."""
    st.markdown(f"**{title}**")
    st.bar_chart(
        pd.DataFrame({"Value": [base, opt]}, index=["Baseline", "Optimized"]),
        height=240
    )


def render_analytics():
    page_header(
        "SUSTAINABILITY",
        "Sustainability analytics",
        "How much distance, fuel and CO₂ the optimized route saves compared with the baseline."
    )

    if "route" not in st.session_state:
        empty_state(
            "No optimization to analyse yet",
            "Run a route optimization first. The results will be analysed here.",
            "leaf"
        )
        return

    m = st.session_state.route["metrics"]

    cols = st.columns(4)
    cards = [
        ("Distance saved", f"{m['distance_saved']:.2f} km", "route", f"{m['distance_pct']:.1f}% shorter", ""),
        ("Fuel saved", f"{m['fuel_saved']:.2f} L", "fuel", f"{m['fuel_pct']:.1f}% less fuel", "amber"),
        ("CO₂ saved", f"{m['co2_saved']:.2f} kg", "leaf", "Estimated emissions", ""),
        ("CO₂ reduction", f"{m['co2_pct']:.1f}%", "trend-down", "Optimized vs baseline", "blue"),
    ]
    for c, (label, value, ico, hint, tone) in zip(cols, cards):
        with c:
            kpi(label, value, ico, hint, tone)

    section_title("Baseline vs optimized", "Lower is better in every chart.")

    c1, c2, c3 = st.columns(3)
    with c1:
        _chart("Distance (km)", m["baseline_distance"], m["optimized_distance"])
    with c2:
        if str(m.get("fuel_type", "")).upper() == "ELECTRIC" and "baseline_energy_kwh" in m:
            _chart("Energy (kWh)", m["baseline_energy_kwh"], m["optimized_energy_kwh"])
        else:
            _chart("Fuel (L)", m["baseline_fuel"], m["optimized_fuel"])
    with c3:
        _chart("CO₂ (kg)", m["baseline_co2"], m["optimized_co2"])

    st.info(
        "Fuel = distance ÷ fuel efficiency. CO₂ = fuel × emission factor. "
        "Values are estimates. Geopy/Haversine is geographical distance, not road distance."
    )
