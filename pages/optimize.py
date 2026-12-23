import json

import streamlit as st


from data_processing.datasets import (
    list_datasets,
    load_dataset
)

from routing.geospatial import (
    build_distance_matrix
)

from routing.baseline import (
    baseline_route,
    nearest_neighbour_route,
    route_distance
)

from routing.ortools_optimizer import (
    optimize_route
)

from analytics.metrics import (
    calculate,
    calculate_route_metrics
)

from routing.comparison import (
    compare_vehicles,
    comparison_dataframe,
    baseline_comparison
)

from sustainability.costs import (
    load_parameters,
    co2_factor_for
)



from database.db import (
    query,
    execute
)

from auth.auth import (
    log_activity
)

from ui.styles import (
    page_header,
    section_title,
    empty_state
)


def render_optimize():

    # ============================================================
    # PAGE HEADER
    # ============================================================

    page_header(
        "ROUTE ENGINE",
        "Optimize delivery route",
        "Generate a vehicle-aware delivery route while respecting "
        "vehicle capacity and maximum operating range."
    )

    # ============================================================
    # LOAD DATASETS
    # ============================================================

    try:

        datasets = list_datasets()

    except Exception as e:

        st.error(
            f"Unable to load datasets: {e}"
        )

        return

    if not datasets:

        empty_state(
            "No dataset available",
            "Create a dataset first from Deliveries → Upload your CSV.",
            "database"
        )

        return

    # ============================================================
    # DATASET SELECTION
    # ============================================================

    section_title(
        "Dataset & depot",
        "Choose the delivery dataset and the location the vehicle starts from.",
        step=1
    )

    dataset_labels = {
        f"{d['name']} • {d['location_count']} locations": d["id"]
        for d in datasets
    }

    selected_dataset_label = st.selectbox(
        "Delivery Dataset",
        list(dataset_labels.keys())
    )

    dataset_id = dataset_labels[
        selected_dataset_label
    ]

    try:

        df = load_dataset(dataset_id)

    except Exception as e:

        st.error(
            f"Unable to load selected dataset: {e}"
        )

        return

    if len(df) < 2:

        st.warning(
            "At least two locations are required "
            "to generate a route."
        )

        return

    # ============================================================
    # DEPOT SELECTION
    # ============================================================

    depot = st.selectbox(
        "Depot",
        range(len(df)),
        format_func=lambda i:
            f"{df.iloc[i].delivery_id} — "
            f"{df.iloc[i].location_name}"
    )

    # ============================================================
    # OPTIMIZATION OBJECTIVE
    # ============================================================

    cost_params = load_parameters()

    section_title(
        "Optimization objective",
        "Decide what the optimizer should minimise.",
        step=2
    )

    objective_labels = {
        "Shortest distance": "DISTANCE",
        "Lowest estimated CO₂ (load-aware)": "CO2",
        "Balanced (distance + CO₂)": "BALANCED"
    }

    objective_label = st.selectbox(
        "Optimization objective",
        list(objective_labels.keys())
    )

    objective = objective_labels[objective_label]

    st.caption(
        "CO₂-aware objectives use a load-aware consumption model: "
        "fuel/energy per km rises with the payload still on board "
        f"(+{cost_params['load_consumption_factor'] * 100:.0f}% when "
        "fully loaded, configurable in System Settings). Routes then "
        "favour dropping heavy packages early; the CO₂ gain over the "
        "shortest route is usually modest and is larger when package "
        "weights vary."
    )

    # ============================================================
    # VEHICLE SELECTION
    # ============================================================

    section_title(
        "Vehicle",
        "Compare the available vehicles, then pick the one to use.",
        step=3
    )

    current_user = st.session_state.user

    if current_user["role"] == "ADMIN":

        # Administrators can view all active vehicles
        vehicles = query(
            """
            SELECT
                v.*,
                u.name AS assigned_user_name,
                u.email AS assigned_user_email
            FROM vehicles v
            LEFT JOIN users u
                ON v.assigned_user_id = u.id
            WHERE v.status='Active'
            ORDER BY v.vehicle_code
            """
        )

    else:

        # Operations users can only use vehicles assigned to them
        vehicles = query(
            """
            SELECT
                v.*,
                u.name AS assigned_user_name,
                u.email AS assigned_user_email
            FROM vehicles v
            LEFT JOIN users u
                ON v.assigned_user_id = u.id
            WHERE v.status='Active'
            AND v.assigned_user_id=%s
            ORDER BY v.vehicle_code
            """,
            (current_user["id"],)
        )
    if not vehicles:

        st.warning(
            "No active vehicles are available. "
            "Ask an administrator to register a vehicle."
        )

        return

    # ============================================================
    # VEHICLE COMPARISON ENGINE
    # ============================================================

    st.markdown("#### Vehicle comparison & recommendation")

    criterion_labels = {
        "Lowest estimated CO₂": "CO2",
        "Lowest operating cost": "COST",
        "Shortest feasible distance": "DISTANCE"
    }

    criterion_label = st.selectbox(
        "Recommend a vehicle by",
        list(criterion_labels.keys())
    )

    criterion = criterion_labels[criterion_label]

    comparison_signature = (
        dataset_id,
        depot,
        objective,
        criterion,
        tuple(v["id"] for v in vehicles)
    )

    if st.button(
        "Compare all available vehicles",
        use_container_width=True
    ):

        try:

            with st.spinner(
                "Checking feasibility, optimizing a route for each "
                "vehicle and comparing CO₂ and cost..."
            ):

                comparison = compare_vehicles(
                    df,
                    depot,
                    vehicles,
                    cost_params,
                    objective=objective,
                    criterion=criterion
                )

            comparison["signature"] = comparison_signature

            st.session_state.vehicle_comparison = comparison

            log_activity(
                "VEHICLE_COMPARISON",
                (
                    f"Compared {len(vehicles)} vehicle(s) for dataset "
                    f"'{selected_dataset_label}' "
                    f"(objective {objective}, criterion {criterion})"
                )
            )

        except Exception as e:

            st.error(f"Vehicle comparison failed: {e}")

    comparison = st.session_state.get("vehicle_comparison")

    recommended_vehicle_id = None

    if comparison:

        if comparison.get("signature") != comparison_signature:

            st.caption(
                "Dataset, depot, objective, criterion or fleet changed "
                "since the last comparison. Run the comparison again."
            )

        else:

            comparison_df = comparison_dataframe(comparison)

            st.dataframe(
                comparison_df,
                use_container_width=True,
                hide_index=True
            )

            if comparison["recommended"]:

                st.success(comparison["explanation"])

                for note in comparison["notes"]:
                    st.info(note)

                recommended_vehicle_id = (
                    comparison["recommended"]["vehicle_id"]
                )

            else:

                st.error(comparison["explanation"])

            st.download_button(
                "Download comparison (CSV)",
                comparison_df.to_csv(index=False).encode("utf-8"),
                "ecoroute_vehicle_comparison.csv",
                "text/csv"
            )

    vehicle_labels = {}

    for vehicle in vehicles:

        fuel_type = vehicle.get(
            "fuel_type",
            "DIESEL"
        )

        assigned_user = vehicle.get(
            "assigned_user_name"
        )

        if assigned_user:

            assignment_text = (
                f" • Assigned to {assigned_user}"
            )

        else:

            assignment_text = " • Unassigned"

        label = (
            f"{vehicle['vehicle_code']} • "
            f"{vehicle['vehicle_type']} • "
            f"{fuel_type}"
            f"{assignment_text}"
        )

        vehicle_labels[label] = vehicle

    default_vehicle_index = 0

    if recommended_vehicle_id is not None:

        for position, candidate in enumerate(vehicle_labels.values()):

            if candidate["id"] == recommended_vehicle_id:
                default_vehicle_index = position
                break

    selected_vehicle_label = st.selectbox(
        "Vehicle",
        list(vehicle_labels.keys()),
        index=default_vehicle_index
    )

    vehicle = vehicle_labels[
        selected_vehicle_label
    ]

    # ============================================================
    # VEHICLE INFORMATION
    # ============================================================

    fuel_type = vehicle.get(
        "fuel_type",
        "DIESEL"
    )

    efficiency = float(
        vehicle.get(
            "fuel_efficiency_km_per_l"
        ) or 15
    )

    capacity = float(
        vehicle.get(
            "capacity_kg"
        ) or 1000
    )

    max_range = float(
        vehicle.get(
            "max_range_km"
        ) or 500
    )

    # Display vehicle characteristics.

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Vehicle",
            vehicle["vehicle_code"]
        )

    with col2:

        st.metric(
            "Fuel / Energy",
            fuel_type
        )

    with col3:

        st.metric(
            "Capacity",
            f"{capacity:,.0f} kg"
        )

    with col4:

        st.metric(
            "Maximum Range",
            f"{max_range:,.0f} km"
        )

    # ============================================================
    # VEHICLE ASSIGNMENT INFORMATION
    # ============================================================

    assigned_operator = vehicle.get(
        "assigned_user_name"
    )

    if assigned_operator:

        st.caption(
            f"Assigned Operations User: "
            f"{assigned_operator}"
        )

    else:

        st.caption(
            "Vehicle is currently unassigned."
        )

    # ============================================================
    # DISTANCE METHOD
    # ============================================================

    st.info(
        "Distance method: Geopy geographical distance "
        "(geodesic/Haversine-style calculation). "
        "This project does not currently use live road-network "
        "or traffic distance."
    )

    # ============================================================
    # PACKAGE WEIGHTS
    # ============================================================

    if "package_weight" in df.columns:

        package_weights = (
            df["package_weight"]
            .fillna(0)
            .astype(float)
            .tolist()
        )

    else:

        package_weights = [
            0.0
            for _ in range(len(df))
        ]

        st.caption(
            "Package weight information is not available "
            "in this dataset. Capacity checking will therefore "
            "treat delivery weights as zero."
        )

    total_package_weight = sum(
        package_weights
    )

    # Show total package load.

    st.metric(
        "Total Package Weight",
        f"{total_package_weight:,.2f} kg"
    )

    if total_package_weight > capacity:

        st.error(
            f"Vehicle capacity exceeded. "
            f"The dataset contains "
            f"{total_package_weight:,.2f} kg, while "
            f"{vehicle['vehicle_code']} can carry only "
            f"{capacity:,.2f} kg."
        )

        return

    # ============================================================
    # OPTIMIZATION BUTTON
    # ============================================================

    section_title(
        "Generate route",
        "Runs OR-Tools with the options selected above.",
        step=4
    )

    generate_route = st.button(
        "Generate Optimized Route",
        type="primary",
        use_container_width=True
    )

    if generate_route:

        try:

            with st.spinner(
                "Calculating distance matrix and "
                "optimizing vehicle-aware route..."
            ):

                # ------------------------------------------------
                # BUILD DISTANCE MATRIX
                # ------------------------------------------------

                matrix = build_distance_matrix(
                    df
                )

                # ------------------------------------------------
                # BASELINE ROUTE
                # ------------------------------------------------

                baseline = baseline_route(
                    len(df),
                    depot
                )

                # ------------------------------------------------
                # OR-TOOLS OPTIMIZATION
                # ------------------------------------------------

                optimized = optimize_route(
                    matrix,
                    depot=depot,
                    package_weights=package_weights,
                    vehicle_capacity_kg=capacity,
                    max_range_km=max_range,
                    objective=objective,
                    load_factor=cost_params[
                        "load_consumption_factor"
                    ],
                    balance_weight=cost_params[
                        "balanced_emission_weight"
                    ]
                )

                # ------------------------------------------------
                # ROUTE DISTANCES
                # ------------------------------------------------

                baseline_distance = route_distance(
                    baseline,
                    matrix
                )

                optimized_distance = route_distance(
                    optimized,
                    matrix
                )

                # ------------------------------------------------
                # RANGE VALIDATION
                # ------------------------------------------------

                if optimized_distance > max_range:

                    raise RuntimeError(
                        f"The optimized route is "
                        f"{optimized_distance:.2f} km, which exceeds "
                        f"the selected vehicle's maximum range of "
                        f"{max_range:.2f} km."
                    )

                # ------------------------------------------------
                # SUSTAINABILITY + COST METRICS
                # (fuel-specific CO₂ factor, EV grid factor,
                #  load-aware consumption)
                # ------------------------------------------------

                co2_factor = co2_factor_for(
                    fuel_type,
                    cost_params
                )

                metrics = calculate_route_metrics(
                    baseline,
                    optimized,
                    matrix,
                    package_weights,
                    capacity,
                    fuel_type,
                    efficiency,
                    co2_factor,
                    cost_params
                )

                # ------------------------------------------------
                # FAIR BASELINE COMPARISON
                # ------------------------------------------------

                nearest = nearest_neighbour_route(
                    matrix,
                    depot
                )

                baseline_table = baseline_comparison(
                    {
                        "Dataset order": baseline,
                        "Nearest neighbour": nearest,
                        "OR-Tools optimized": optimized
                    },
                    matrix,
                    package_weights,
                    capacity,
                    fuel_type,
                    efficiency,
                    cost_params
                )

                # ------------------------------------------------
                # STORE RESULT IN SESSION
                # ------------------------------------------------

                st.session_state.route = {

                    "df": df,

                    "baseline": baseline,

                    "optimized": optimized,

                    "metrics": metrics,

                    "vehicle": vehicle,

                    "objective": objective_label,

                    "baseline_table": baseline_table
                }

                # ------------------------------------------------
                # SAVE ROUTE RESULT TO DATABASE
                # ------------------------------------------------

                execute(
                    """
                    INSERT INTO route_results
                    (
                        dataset_id,
                        depot_delivery_id,
                        vehicle_id,
                        baseline_distance_km,
                        optimized_distance_km,
                        baseline_fuel_l,
                        optimized_fuel_l,
                        baseline_co2_kg,
                        optimized_co2_kg,
                        baseline_route_json,
                        optimized_route_json,
                        created_by
                    )
                    VALUES
                    (
                        %s,%s,%s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s
                    )
                    """,
                    (
                        dataset_id,
                        df.iloc[depot].delivery_id,
                        vehicle["id"],
                        metrics["baseline_distance"],
                        metrics["optimized_distance"],
                        metrics["baseline_fuel"],
                        metrics["optimized_fuel"],
                        metrics["baseline_co2"],
                        metrics["optimized_co2"],
                        json.dumps(baseline),
                        json.dumps(optimized),
                        st.session_state.user["id"]
                    )
                )

                # ------------------------------------------------
                # ACTIVITY LOG
                # ------------------------------------------------

                log_activity(
                    "OPTIMIZATION",
                    (
                        f"Dataset '{selected_dataset_label}' "
                        f"optimized using vehicle "
                        f"{vehicle['vehicle_code']} "
                        f"({fuel_type}), objective: {objective}"
                    )
                )

            st.success(
                "Vehicle-aware route optimization completed successfully."
            )

        except Exception as e:

            st.error(
                f"Route optimization failed: {e}"
            )

            return

    # ============================================================
    # DISPLAY RESULTS
    # ============================================================

    if "route" not in st.session_state:

        return

    result = st.session_state.route

    metrics = result["metrics"]

    selected_vehicle = result["vehicle"]

    # ============================================================
    # VEHICLE SUMMARY
    # ============================================================

    section_title("Results", "Outcome of the latest optimization in this session.")

    st.markdown("#### Selected vehicle")

    v1, v2, v3, v4 = st.columns(4)

    with v1:

        st.metric(
            "Vehicle",
            selected_vehicle["vehicle_code"]
        )

    with v2:

        st.metric(
            "Fuel / Energy",
            selected_vehicle.get(
                "fuel_type",
                "DIESEL"
            )
        )

    with v3:

        st.metric(
            "Capacity",
            f"{float(selected_vehicle.get('capacity_kg') or 0):,.0f} kg"
        )

    with v4:

        st.metric(
            "Range",
            f"{float(selected_vehicle.get('max_range_km') or 0):,.0f} km"
        )

    # ============================================================
    # ROUTE DISTANCE METRICS
    # ============================================================

    st.markdown("#### Route performance")

    c1, c2, c3 = st.columns(3)

    with c1:

        st.metric(
            "Baseline Distance",
            f"{metrics['baseline_distance']:.2f} km"
        )

    with c2:

        st.metric(
            "Optimized Distance",
            f"{metrics['optimized_distance']:.2f} km"
        )

    with c3:

        st.metric(
            "Distance Saved",
            f"{metrics['distance_saved']:.2f} km",
            f"{metrics['distance_pct']:.1f}%"
        )

    # ============================================================
    # SUSTAINABILITY METRICS
    # ============================================================

    st.markdown("#### Sustainability impact")

    s1, s2, s3 = st.columns(3)

    with s1:

        st.metric(
            "Baseline CO₂",
            f"{metrics['baseline_co2']:.2f} kg"
        )

    with s2:

        st.metric(
            "Optimized CO₂",
            f"{metrics['optimized_co2']:.2f} kg"
        )

    with s3:

        st.metric(
            "CO₂ Saved",
            f"{metrics['co2_saved']:.2f} kg",
            f"{metrics['co2_pct']:.1f}%"
        )

    # ============================================================
    # FUEL / ENERGY
    # ============================================================

    result_fuel_type = str(
        selected_vehicle.get("fuel_type", "DIESEL")
    ).upper()

    st.caption(
        f"Optimization objective: "
        f"{result.get('objective', 'Shortest distance')}"
    )

    if result_fuel_type == "ELECTRIC":

        st.success(
            "Electric vehicle: tailpipe CO₂ is zero. The CO₂ values "
            "shown are estimated grid-related operating emissions "
            "(energy used × grid emission factor), not lifecycle "
            "emissions."
        )

        f1, f2, f3 = st.columns(3)

        with f1:

            st.metric(
                "Baseline Energy",
                f"{metrics['baseline_energy_kwh']:.2f} kWh"
            )

        with f2:

            st.metric(
                "Optimized Energy",
                f"{metrics['optimized_energy_kwh']:.2f} kWh"
            )

        with f3:

            st.metric(
                "Energy Saved",
                f"{metrics['energy_saved_kwh']:.2f} kWh",
                f"{metrics['energy_pct']:.1f}%"
            )

    else:

        f1, f2, f3 = st.columns(3)

        with f1:

            st.metric(
                "Baseline Fuel",
                f"{metrics['baseline_fuel']:.2f} L"
            )

        with f2:

            st.metric(
                "Optimized Fuel",
                f"{metrics['optimized_fuel']:.2f} L"
            )

        with f3:

            st.metric(
                "Fuel Saved",
                f"{metrics['fuel_saved']:.2f} L",
                f"{metrics['fuel_pct']:.1f}%"
            )

    # ============================================================
    # OPERATING COST
    # ============================================================

    st.markdown("#### Estimated operating cost")

    k1, k2, k3 = st.columns(3)

    with k1:

        st.metric(
            "Baseline Cost",
            f"₹{metrics['baseline_cost']:,.2f}"
        )

    with k2:

        st.metric(
            "Optimized Cost",
            f"₹{metrics['optimized_cost']:,.2f}"
        )

    with k3:

        st.metric(
            "Cost Saved",
            f"₹{metrics['cost_saved']:,.2f}",
            f"{metrics['cost_pct']:.1f}%"
        )

    st.caption(
        "Fuel/electricity cost only, using the prices configured in "
        "System Settings. Driver wages, maintenance and tolls are "
        "not included."
    )

    # ============================================================
    # FAIR BASELINE COMPARISON
    # ============================================================

    baseline_table = result.get("baseline_table")

    if baseline_table is not None:

        st.markdown("#### Baseline comparison")

        st.caption(
            "Dataset order is the sequence in which locations appear "
            "in the dataset. Nearest neighbour is a simple greedy "
            "heuristic, so it is a fairer baseline. A negative "
            "improvement means the optimized route is worse."
        )

        st.dataframe(
            baseline_table,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download baseline comparison (CSV)",
            baseline_table.to_csv(index=False).encode("utf-8"),
            "ecoroute_baseline_comparison.csv",
            "text/csv"
        )
