from ortools.constraint_solver import (
    pywrapcp,
    routing_enums_pb2
)


# Cost multiplier used by the CO2 / BALANCED objectives so that the small
# load-dependent term can be represented with integer coefficients.
LOAD_COST_MULTIPLIER = 10 ** 6

OBJECTIVES = ("DISTANCE", "CO2", "BALANCED")


def optimize_route(
    matrix,
    depot=0,
    package_weights=None,
    vehicle_capacity_kg=None,
    max_range_km=None,
    objective="DISTANCE",
    load_factor=0.0,
    balance_weight=0.5,
    time_limit_seconds=5
):
    """
    Optimize a single-vehicle delivery route using OR-Tools.

    The optimizer minimizes total geographical distance while
    respecting optional vehicle capacity and maximum-range constraints.

    Parameters
    ----------
    matrix : distance matrix
        Distance matrix in kilometres.

    depot : int
        Index of the depot location.

    package_weights : list, optional
        Package weight for each delivery location in kg.

    vehicle_capacity_kg : float, optional
        Maximum payload capacity of the selected vehicle.

    max_range_km : float, optional
        Maximum route distance supported by the vehicle.

    objective : {"DISTANCE", "CO2", "BALANCED"}
        DISTANCE  - minimise total distance (original behaviour).
        CO2       - minimise load-aware fuel/energy use, which is
                    proportional to estimated CO2 for one vehicle:
                    SUM( d x (1 + k x load / capacity) ).
        BALANCED  - distance + balance_weight x (load-dependent extra).

        The CO2 term is  k/capacity x SUM( weight_j x distance travelled
        before delivering package j ), i.e. a heavy package that rides
        along for a long distance is "expensive". With load_factor = 0
        all objectives give the shortest route. Otherwise the route
        changes only when that saves load-aware fuel; the gain is
        usually modest and grows when package weights vary.

    load_factor : float
        k in the formula above (0 disables the load-aware term).

    balance_weight : float
        Weight (0..1) of the load-aware term for BALANCED.

    time_limit_seconds : int
        OR-Tools search time limit.

    Returns
    -------
    list
        Optimized route as location indexes.
    """

    n = len(matrix)

    if n == 0:
        raise ValueError("Distance matrix is empty.")

    if depot < 0 or depot >= n:
        raise ValueError("Invalid depot index.")

    # ------------------------------------------------------------
    # DISTANCE MATRIX
    # OR-Tools works best with integer costs.
    # We preserve three decimal places of kilometre precision.
    # ------------------------------------------------------------

    scale = 1000

    integer_matrix = [
        [
            int(round(float(distance) * scale))
            for distance in row
        ]
        for row in matrix
    ]

    # ------------------------------------------------------------
    # OBJECTIVE
    # ------------------------------------------------------------

    objective = str(objective).upper().strip()

    if objective not in OBJECTIVES:
        raise ValueError(
            "Objective must be DISTANCE, CO2 or BALANCED."
        )

    load_weight = {
        "DISTANCE": 0.0,
        "CO2": 1.0,
        "BALANCED": min(max(float(balance_weight), 0.0), 1.0)
    }[objective]

    load_factor = float(load_factor or 0.0)

    if load_factor < 0:
        raise ValueError("Load factor cannot be negative.")

    use_load_cost = (
        load_weight > 0
        and load_factor > 0
        and package_weights is not None
    )

    if use_load_cost and len(package_weights) != n:
        raise ValueError(
            "Package weight count must match the number "
            "of delivery locations."
        )

    # Arc costs are only multiplied when the load-aware term is used,
    # so DISTANCE results are identical to the original optimiser.
    cost_multiplier = (
        LOAD_COST_MULTIPLIER if use_load_cost else 1
    )

    # ------------------------------------------------------------
    # ROUTING MODEL
    # ------------------------------------------------------------

    manager = pywrapcp.RoutingIndexManager(
        n,
        1,
        depot
    )

    routing = pywrapcp.RoutingModel(manager)

    # ------------------------------------------------------------
    # DISTANCE CALLBACK
    # ------------------------------------------------------------

    def distance_callback(from_index, to_index):

        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)

        return integer_matrix[from_node][to_node]

    distance_callback_index = routing.RegisterTransitCallback(
        distance_callback
    )

    def cost_callback(from_index, to_index):

        return (
            distance_callback(from_index, to_index)
            * cost_multiplier
        )

    cost_callback_index = routing.RegisterTransitCallback(
        cost_callback
    )

    routing.SetArcCostEvaluatorOfAllVehicles(
        cost_callback_index
    )

    # ------------------------------------------------------------
    # VEHICLE CAPACITY CONSTRAINT
    # ------------------------------------------------------------

    if (
        package_weights is not None
        and vehicle_capacity_kg is not None
    ):

        if len(package_weights) != n:
            raise ValueError(
                "Package weight count must match the number "
                "of delivery locations."
            )

        capacity = int(
            round(float(vehicle_capacity_kg) * 100)
        )

        # Depot has zero package demand.
        demands = []

        for index, weight in enumerate(package_weights):

            if index == depot:
                demands.append(0)

            else:
                try:
                    value = float(weight)
                except (TypeError, ValueError):
                    value = 0.0

                if value < 0:
                    raise ValueError(
                        "Package weight cannot be negative."
                    )

                demands.append(
                    int(round(value * 100))
                )

        # Check total load before asking OR-Tools to solve.
        total_demand = sum(demands)

        if total_demand > capacity:
            raise ValueError(
                f"Total package weight "
                f"({total_demand / 100:.2f} kg) exceeds "
                f"vehicle capacity "
                f"({capacity / 100:.2f} kg)."
            )

        def demand_callback(index):

            node = manager.IndexToNode(index)

            return demands[node]

        demand_callback_index = routing.RegisterUnaryTransitCallback(
            demand_callback
        )

        routing.AddDimensionWithVehicleCapacity(
            demand_callback_index,
            0,                  # No additional capacity
            [capacity],         # Vehicle capacity
            True,               # Start cumul at zero
            "Capacity"
        )

    # ------------------------------------------------------------
    # MAXIMUM RANGE CONSTRAINT  (+ cumulative distance dimension)
    # ------------------------------------------------------------
    # The "Range" dimension tracks the distance travelled so far.
    # It enforces the vehicle range and is also what the load-aware
    # objective uses to price "package weight x distance carried".

    max_range_scaled = None

    if max_range_km is not None:

        max_range = float(max_range_km)

        if max_range <= 0:
            raise ValueError(
                "Vehicle maximum range must be greater than zero."
            )

        max_range_scaled = int(
            round(max_range * scale)
        )

    if max_range_scaled is not None or use_load_cost:

        if max_range_scaled is None:
            # No range limit: use an upper bound on any route length.
            max_range_scaled = sum(
                max(row) for row in integer_matrix
            ) + 1

        routing.AddDimension(
            distance_callback_index,
            0,                  # No slack
            max_range_scaled,   # Maximum route distance
            True,               # Start at zero
            "Range"
        )

    if use_load_cost:

        range_dimension = routing.GetDimensionOrDie("Range")

        denominator = float(vehicle_capacity_kg or 0.0)

        if denominator <= 0:
            denominator = max(
                sum(
                    max(float(w or 0.0), 0.0)
                    for i, w in enumerate(package_weights)
                    if i != depot
                ),
                1.0
            )

        for node in range(n):

            if node == depot:
                continue

            try:
                weight = max(float(package_weights[node]), 0.0)
            except (TypeError, ValueError):
                weight = 0.0

            coefficient = int(
                round(
                    load_weight
                    * load_factor
                    * weight
                    / denominator
                    * LOAD_COST_MULTIPLIER
                )
            )

            if coefficient > 0:
                # cost = coefficient x (distance travelled on arrival)
                range_dimension.SetCumulVarSoftUpperBound(
                    manager.NodeToIndex(node),
                    0,
                    coefficient
                )

    # ------------------------------------------------------------
    # SEARCH PARAMETERS
    # ------------------------------------------------------------

    search_parameters = (
        pywrapcp.DefaultRoutingSearchParameters()
    )

    search_parameters.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    )

    search_parameters.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )

    search_parameters.time_limit.seconds = int(time_limit_seconds)

    # ------------------------------------------------------------
    # SOLVE
    # ------------------------------------------------------------

    solution = routing.SolveWithParameters(
        search_parameters
    )

    if not solution:

        raise RuntimeError(
            "No feasible route found for the selected vehicle. "
            "Try a vehicle with greater capacity or range."
        )

    # ------------------------------------------------------------
    # EXTRACT ROUTE
    # ------------------------------------------------------------

    index = routing.Start(0)

    route = []

    while not routing.IsEnd(index):

        route.append(
            manager.IndexToNode(index)
        )

        index = solution.Value(
            routing.NextVar(index)
        )

    # Add final return to depot.
    route.append(
        manager.IndexToNode(index)
    )

    return route