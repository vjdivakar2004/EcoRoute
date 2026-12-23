def baseline_route(n,depot=0): return [depot]+[i for i in range(n) if i!=depot]+[depot]
def route_distance(route,matrix): return sum(float(matrix[route[i]][route[i+1]]) for i in range(len(route)-1))


def nearest_neighbour_route(matrix, depot=0):
    """
    Greedy nearest-neighbour baseline.

    Start at the depot, repeatedly travel to the closest unvisited
    location, then return to the depot. It is a simple, widely used
    heuristic, so it is a fairer baseline than visiting locations in
    the order in which they appear in the dataset.
    """
    n = len(matrix)
    route = [depot]
    visited = {depot}
    current = depot

    while len(visited) < n:
        nearest = min(
            (i for i in range(n) if i not in visited),
            key=lambda i: (float(matrix[current][i]), i)
        )
        route.append(nearest)
        visited.add(nearest)
        current = nearest

    route.append(depot)
    return route
