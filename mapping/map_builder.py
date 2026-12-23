
import folium
from folium.plugins import PolyLineTextPath


def route_map(df, baseline=None, optimized=None):

    df = df.reset_index(drop=True).copy()

    center_lat = float(df["latitude"].mean())
    center_lon = float(df["longitude"].mean())

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=11,
        tiles="OpenStreetMap",
        control_scale=True
    )

    # Build a lookup of each location's visit order.
    visit_order = {}

    if optimized:
        for stop_number, index in enumerate(optimized[:-1], start=1):
            visit_order[index] = stop_number

    # Add numbered delivery markers with hover tooltips.
    for index, row in df.iterrows():

        stop_number = visit_order.get(index)
        is_depot = bool(
            optimized and
            optimized[0] == index
        )

        if is_depot:
            marker_color = "#1d4ed8"
            marker_label = f"START / DEPOT — Stop {stop_number}"
        elif stop_number is not None:
            marker_color = "#15803d"
            marker_label = f"STOP {stop_number}"
        else:
            marker_color = "#64748b"
            marker_label = "Delivery Location"

        location_name = str(row["location_name"])
        delivery_id = str(row["delivery_id"])
        address = str(row.get("address", ""))

        popup_html = f"""
        <div style="font-family:Arial,sans-serif;width:230px;">
            <div style="font-size:12px;color:{marker_color};
                        font-weight:bold;margin-bottom:6px;">
                {marker_label}
            </div>
            <div style="font-size:15px;font-weight:bold;">
                {location_name}
            </div>
            <div style="font-size:12px;margin-top:5px;">
                Delivery ID: {delivery_id}
            </div>
            <div style="font-size:12px;color:#64748b;margin-top:5px;">
                {address}
            </div>
        </div>
        """

        folium.Marker(
            location=[
                float(row["latitude"]),
                float(row["longitude"])
            ],
            tooltip=folium.Tooltip(
                f"{marker_label} | {location_name}",
                sticky=True
            ),
            popup=folium.Popup(
                popup_html,
                max_width=300
            ),
            icon=folium.DivIcon(
                html=f"""
                <div style="
                    background:{marker_color};
                    color:white;
                    border:2px solid white;
                    border-radius:50%;
                    width:29px;
                    height:29px;
                    line-height:25px;
                    text-align:center;
                    font-weight:bold;
                    font-size:12px;
                    box-shadow:0 1px 5px rgba(0,0,0,0.4);
                ">{stop_number if stop_number is not None else "•"}</div>
                """,
                icon_size=(29, 29),
                icon_anchor=(14, 14)
            )
        ).add_to(m)

    def route_points(route):
        return [
            [
                float(df.iloc[index]["latitude"]),
                float(df.iloc[index]["longitude"])
            ]
            for index in route
        ]

    # Baseline route: dotted slate line for comparison.
    if baseline is not None and len(baseline) >= 2:

        folium.PolyLine(
            locations=route_points(baseline),
            color="#64748b",
            weight=4,
            opacity=0.75,
            dash_array="4, 10",
            tooltip="Baseline Route"
        ).add_to(m)

    # Optimized route: solid green line with directional arrows.
    if optimized is not None and len(optimized) >= 2:

        optimized_points = route_points(optimized)

        optimized_line = folium.PolyLine(
            locations=optimized_points,
            color="#16a34a",
            weight=6,
            opacity=0.95,
            tooltip="Optimized Route — Follow the arrows"
        ).add_to(m)

        # Repeat arrows along the line to indicate travel direction.
        PolyLineTextPath(
            optimized_line,
            "▶",
            repeat=True,
            offset=7,
            attributes={
                "fill": "#14532d",
                "font-weight": "bold",
                "font-size": "16"
            }
        ).add_to(m)

    # Keep all delivery locations visible.
    m.fit_bounds(
        [
            [
                float(df["latitude"].min()),
                float(df["longitude"].min())
            ],
            [
                float(df["latitude"].max()),
                float(df["longitude"].max())
            ]
        ]
    )

    return m
