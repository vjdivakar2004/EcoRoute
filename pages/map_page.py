import html

import streamlit as st
from mapping.map_builder import route_map
from streamlit_folium import st_folium
from ui.styles import page_header, section_title, empty_state, kpi, _html


def render_map_page():

    page_header(
        "GEOSPATIAL VIEW",
        "Interactive delivery map",
        "Explore delivery locations, follow the optimized route arrows, "
        "and use the numbered itinerary to plan each stop."
    )

    if "route" not in st.session_state:
        empty_state(
            "No optimized route yet",
            "Go to Route Optimization and generate a route. It will be drawn here.",
            "map"
        )
        return

    result = st.session_state.route

    df = result["df"].reset_index(drop=True)
    baseline = result["baseline"]
    optimized = result["optimized"]
    metrics = result["metrics"]
    vehicle = result["vehicle"]

    # Route overview
    section_title("Route overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        kpi("Vehicle", vehicle["vehicle_code"], "truck")

    with col2:
        kpi("Baseline distance", f"{metrics['baseline_distance']:.2f} km", "route", None, "slate")

    with col3:
        kpi("Optimized distance", f"{metrics['optimized_distance']:.2f} km", "route")

    with col4:
        kpi("Distance saved", f"{metrics['distance_saved']:.2f} km", "trend-down", None, "blue")

    # Route map
    section_title("Route map", "Hover a marker to identify the location, click it for the address.")

    st.markdown(
        _html(
            '<div class="legend">'
            '<span class="legend-item"><span class="legend-dot" style="background:#1d4ed8"></span>Start / depot</span>'
            '<span class="legend-item"><span class="legend-dot" style="background:#15803d"></span>Delivery stop</span>'
            '<span class="legend-item"><span class="legend-line" style="border-color:#16a34a"></span>Optimized route</span>'
            '<span class="legend-item"><span class="legend-line" style="border-top-style:dashed;border-color:#64748b"></span>Baseline route</span>'
            '</div>'
        ),
        unsafe_allow_html=True
    )
    st.write("")

    route_map_object = route_map(
        df,
        baseline=baseline,
        optimized=optimized
    )

    st_folium(
        route_map_object,
        width="100%",
        height=650,
        key="ecoroute_interactive_map"
    )

    # Ordered delivery itinerary
    section_title(
        "Delivery sequence",
        "Follow these stops in order. The final step returns to the depot "
        "when the route includes a return journey."
    )

    # OR-Tools returns the depot again at the end.
    route_stops = list(optimized)

    returns_to_depot = (
        len(route_stops) >= 2
        and route_stops[0] == route_stops[-1]
    )

    if returns_to_depot:
        delivery_stops = route_stops[:-1]
    else:
        delivery_stops = route_stops

    items = []

    for position, index in enumerate(delivery_stops, start=1):

        row = df.iloc[index]

        if position == 1:
            label, color = "START — DEPOT", "#1d4ed8"
        else:
            label, color = f"STOP {position}", "#15803d"

        address = html.escape(str(row.get("address", "") or ""))
        meta = f"Delivery ID {html.escape(str(row['delivery_id']))}"
        if address:
            meta += f" &middot; {address}"
        meta += (
            f"<br>{float(row['latitude']):.6f}, "
            f"{float(row['longitude']):.6f}"
        )

        items.append(
            f'<div class="tl-item"><div class="tl-dot" style="background:{color}">{position}</div>'
            f'<div class="tl-card"><div class="tl-tag" style="color:{color}">{label}</div>'
            f'<div class="tl-name">{html.escape(str(row["location_name"]))}</div>'
            f'<div class="tl-meta">{meta}</div></div></div>'
        )

    if returns_to_depot:
        items.append(
            '<div class="tl-item"><div class="tl-dot" style="background:#64748b">&#8617;</div>'
            '<div class="tl-card"><div class="tl-tag" style="color:#64748b">RETURN</div>'
            '<div class="tl-name">Return to the starting depot</div>'
            '<div class="tl-meta">The optimized route includes a return journey.</div></div></div>'
        )

    st.markdown(_html(f'<div class="tl">{"".join(items)}</div>'), unsafe_allow_html=True)
