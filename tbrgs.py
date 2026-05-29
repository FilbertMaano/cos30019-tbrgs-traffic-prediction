"""
tbrgs.py
--------
Traffic-Based Route Guidance System (TBRGS)
Integrates Part A search algorithms with predicted travel times.

Takes the A* search from Assignment 2A and adapts it to:
  - Use SCATS site numbers as nodes
  - Use predicted travel time (seconds) as edge cost
  - Return the top-k paths (default k=5) from origin to destination
  - Use Euclidean (Haversine) distance as the A* heuristic

Usage:
    from tbrgs import TBRGS
    system = TBRGS("data/Scats Data October 2006.xls")
    routes = system.find_routes(origin=2000, destination=3002, k=5)
    for route in routes:
        print(route)
"""

import heapq
import math
from travel_time import haversine_distance_km, calculate_travel_time, SPEED_LIMIT
from graph_builder import load_scats_data, get_site_info, build_graph, get_average_flow


class TBRGS:
    """
    Traffic-Based Route Guidance System.

    Builds the Boroondara road network from SCATS data,
    then finds the top-k fastest routes between any two SCATS sites.
    """

    def __init__(self, scats_filepath: str, flow_dict: dict = None):
        """
        Initialise the TBRGS with SCATS data.

        Args:
            scats_filepath: path to data/Scats Data October 2006.xls
            flow_dict: optional dict {site_id: predicted_flow_veh_per_hour}
                       If None, uses historical averages from the dataset.
        """
        print("Loading SCATS data...")
        self.df = load_scats_data(scats_filepath)
        self.sites = get_site_info(self.df)
        self.site_lookup = self.sites.set_index("site_id").to_dict("index")

        # Use provided predictions or fall back to historical averages
        if flow_dict is not None:
            self.flow_dict = flow_dict
        else:
            print("No ML predictions provided — using historical average flows.")
            self.flow_dict = get_average_flow(self.df)

        print("Building road network graph...")
        self.graph = build_graph(self.sites, self.flow_dict)

        total_edges = sum(len(v) for v in self.graph.values())
        print(f"Graph ready: {len(self.sites)} sites, {total_edges} edges.\n")

    def update_flows(self, flow_dict: dict):
        """
        Update edge costs with new ML-predicted flow values and rebuild graph.

        Call this when new predictions are available (e.g. different time slot).

        Args:
            flow_dict: dict { site_id: predicted_flow_veh_per_hour }
        """
        self.flow_dict = flow_dict
        self.graph = build_graph(self.sites, self.flow_dict)

    def _heuristic(self, site_a: int, site_b: int) -> float:
        """
        A* heuristic: estimated travel time (seconds) from site_a to site_b
        assuming free-flow speed (60 km/hr = speed limit).

        This is admissible because actual travel time >= free-flow time.

        Args:
            site_a: current site ID
            site_b: goal site ID

        Returns:
            estimated travel time in seconds
        """
        if site_a not in self.site_lookup or site_b not in self.site_lookup:
            return 0.0

        info_a = self.site_lookup[site_a]
        info_b = self.site_lookup[site_b]
        dist_km = haversine_distance_km(
            info_a["lat"], info_a["lon"],
            info_b["lat"], info_b["lon"]
        )
        # Best case: travel at speed limit
        return (dist_km / SPEED_LIMIT) * 3600

    def _astar(self, origin: int, destination: int):
        """
        A* search from origin to destination.
        Returns (total_time_seconds, path) or None if no path found.
        """
        if origin not in self.graph or destination not in self.graph:
            return None

        # Priority queue: (f_cost, g_cost, current_site, path)
        start_h = self._heuristic(origin, destination)
        heap = [(start_h, 0.0, origin, [origin])]
        visited = {}  # site_id → best g_cost seen

        while heap:
            f, g, current, path = heapq.heappop(heap)

            # Skip if we've already found a cheaper path to this node
            if current in visited and visited[current] <= g:
                continue
            visited[current] = g

            if current == destination:
                return (g, path)

            for neighbour, edge_cost in self.graph.get(current, []):
                new_g = g + edge_cost
                # Skip if we already have a cheaper path to this neighbour
                if neighbour in visited and visited[neighbour] <= new_g:
                    continue
                new_h = self._heuristic(neighbour, destination)
                new_f = new_g + new_h
                heapq.heappush(heap, (new_f, new_g, neighbour, path + [neighbour]))

        return None  # No path found

    def _yen_k_shortest(self, origin: int, destination: int, k: int = 5):
        """
        Yen's K-Shortest Paths algorithm.
        Finds the top-k shortest (fastest) paths from origin to destination.

        Returns a list of (total_time_seconds, path) tuples, sorted by time.
        """
        # Find the shortest path first
        result = self._astar(origin, destination)
        if result is None:
            return []

        shortest = result
        A = [shortest]   # confirmed k-shortest paths
        B = []           # candidate paths (heap)

        for k_idx in range(1, k):
            prev_path = A[k_idx - 1][1]

            for spur_idx in range(len(prev_path) - 1):
                spur_node = prev_path[spur_idx]
                root_path = prev_path[:spur_idx + 1]
                root_cost = A[k_idx - 1][0] - self._path_cost(prev_path[spur_idx:])

                # Temporarily remove edges used by previous k paths
                removed_edges = []
                for path_time, path in A:
                    if len(path) > spur_idx and path[:spur_idx + 1] == root_path:
                        # Remove the edge from spur_node to next node in this path
                        next_node = path[spur_idx + 1]
                        if next_node in [n for n, _ in self.graph.get(spur_node, [])]:
                            orig_edges = self.graph[spur_node]
                            self.graph[spur_node] = [(n, c) for n, c in orig_edges if n != next_node]
                            removed_edges.append((spur_node, next_node, orig_edges))

                # Temporarily remove root path nodes from graph (except spur)
                removed_nodes = {}
                for node in root_path[:-1]:
                    if node in self.graph:
                        removed_nodes[node] = self.graph[node]
                        self.graph[node] = []

                # Find spur path
                spur_result = self._astar(spur_node, destination)

                # Restore graph
                for node, edges in removed_nodes.items():
                    self.graph[node] = edges
                for spur_node_r, next_node_r, orig_edges_r in removed_edges:
                    self.graph[spur_node_r] = orig_edges_r

                if spur_result is not None:
                    spur_cost, spur_path = spur_result
                    total_cost = root_cost + spur_cost
                    total_path = root_path[:-1] + spur_path

                    candidate = (total_cost, total_path)
                    if candidate not in B:
                        heapq.heappush(B, (total_cost, total_path))

            if not B:
                break

            next_best_cost, next_best_path = heapq.heappop(B)
            A.append((next_best_cost, next_best_path))

        return A

    def _path_cost(self, path: list) -> float:
        """Calculate the travel time cost of a path segment."""
        cost = 0.0
        for i in range(len(path) - 1):
            a, b = path[i], path[i + 1]
            for neighbour, edge_cost in self.graph.get(a, []):
                if neighbour == b:
                    cost += edge_cost
                    break
        return cost

    def find_routes(self, origin: int, destination: int, k: int = 5) -> list:
        """
        Find the top-k fastest routes from origin to destination.

        Args:
            origin:      SCATS site number (e.g. 2000)
            destination: SCATS site number (e.g. 3002)
            k:           number of routes to return (default 5)

        Returns:
            List of route dicts, each containing:
              - rank: route rank (1 = fastest)
              - path: list of SCATS site numbers
              - total_time_seconds: estimated travel time
              - total_time_str: human-readable time string
              - path_str: formatted path string
              - locations: list of location names along the route
        """
        if origin not in self.site_lookup:
            print(f"Error: Origin site {origin} not found in dataset.")
            return []
        if destination not in self.site_lookup:
            print(f"Error: Destination site {destination} not found in dataset.")
            return []

        if origin == destination:
            return [{
                "rank": 1,
                "path": [origin],
                "total_time_seconds": 0,
                "total_time_str": "0 min 0 sec",
                "path_str": str(origin),
                "locations": [self.site_lookup[origin]["location"]]
            }]

        routes = self._yen_k_shortest(origin, destination, k)

        if not routes:
            return []

        result = []
        for rank, (time_sec, path) in enumerate(routes, start=1):
            mins = int(time_sec // 60)
            secs = int(time_sec % 60)
            locations = [
                self.site_lookup[s]["location"]
                if s in self.site_lookup else str(s)
                for s in path
            ]
            result.append({
                "rank": rank,
                "path": path,
                "total_time_seconds": time_sec,
                "total_time_str": f"{mins} min {secs} sec",
                "path_str": " → ".join(str(s) for s in path),
                "locations": locations
            })

        return result

    def get_all_sites(self) -> list:
        """Return list of all available SCATS site IDs."""
        return sorted(self.sites["site_id"].tolist())

    def get_site_name(self, site_id: int) -> str:
        """Return the location name for a given site ID."""
        if site_id in self.site_lookup:
            return self.site_lookup[site_id]["location"]
        return f"Site {site_id}"


if __name__ == "__main__":
    import os
    data_file = "/mnt/user-data/uploads/data/Scats Data October 2006.xls"

    system = TBRGS(data_file)

    print("=" * 60)
    print("TBRGS Demo: Finding top-5 routes from 2000 to 3002")
    print("  Origin:      2000 (WARRIGAL_RD / TOORAK_RD)")
    print("  Destination: 3002 (DENMARK_ST / BARKERS_RD)")
    print("=" * 60)

    routes = system.find_routes(origin=2000, destination=3002, k=5)

    if not routes:
        print("No routes found.")
    else:
        for route in routes:
            print(f"\nRoute {route['rank']}: {route['total_time_str']}")
            print(f"  Path: {route['path_str']}")
            print(f"  Via:  {' → '.join(route['locations'])}")
