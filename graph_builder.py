"""
graph_builder.py
----------------
Builds the Boroondara road network graph from the SCATS dataset.

Nodes  = SCATS site numbers (intersections)
Edges  = connections between nearby sites (within MAX_EDGE_DISTANCE_KM)
Weights = travel time in seconds (via travel_time.py)

Connection strategy: two sites are connected if they share a road name
AND are within MAX_EDGE_DISTANCE_KM km. This is supplemented by a
proximity fallback: any two sites within PROXIMITY_KM are also connected,
ensuring the graph is fully connected across the Boroondara network.
"""

import pandas as pd
import math
from travel_time import haversine_distance_km, calculate_travel_time

# Sites sharing a road name must be within this distance to be connected
MAX_EDGE_DISTANCE_KM = 2.5

# Any two sites within this distance are connected regardless of road name
# (captures intersections on the same corridor that differ in naming)
PROXIMITY_KM = 1.2


def load_scats_data(filepath: str) -> pd.DataFrame:
    """Load and parse the SCATS Excel data file."""
    df = pd.read_excel(filepath, engine="xlrd", sheet_name="Data", header=1)
    df = df.rename(columns={
        "SCATS Number": "site_id",
        "Location": "location",
        "NB_LATITUDE": "lat",
        "NB_LONGITUDE": "lon",
        "Date": "date"
    })
    df = df.dropna(subset=["site_id"])
    df["site_id"] = df["site_id"].astype(int)
    # Remove rows with clearly bad coordinates
    df = df[(df["lat"].abs() > 1) & (df["lon"].abs() > 1)]
    return df


def get_site_info(df: pd.DataFrame) -> pd.DataFrame:
    """Extract unique site metadata with averaged coordinates."""
    sites = df.groupby("site_id").agg(
        lat=("lat", "mean"),
        lon=("lon", "mean"),
        location=("location", "first")
    ).reset_index()
    return sites


def extract_road_names(location: str) -> list:
    """Extract road names from a location string."""
    for sep in [' N of ', ' S of ', ' E of ', ' W of ',
                ' NE of ', ' SW of ', ' NW of ', ' SE of ',
                ' N OF ', ' S OF ', ' E OF ', ' W OF ',
                ' NE OF ', ' SW OF ', ' NW OF ', ' SE OF ']:
        location = location.replace(sep, '|')
    return [r.strip() for r in location.split('|') if r.strip()]


def build_graph(sites: pd.DataFrame, flow_dict: dict = None) -> dict:
    """
    Build a directed adjacency graph of SCATS sites.

    Two sites are connected if:
      1. They share a road name AND are within MAX_EDGE_DISTANCE_KM, OR
      2. They are within PROXIMITY_KM of each other (proximity fallback)

    Edge weight = travel time in seconds from source to destination.

    Args:
        sites:     DataFrame from get_site_info()
        flow_dict: dict {site_id: flow_veh_per_hour} for edge cost calculation

    Returns:
        graph: dict { site_id: [(neighbour_id, travel_time_seconds), ...] }
               sorted ascending by neighbour site_id (tie-breaking)
    """
    if flow_dict is None:
        flow_dict = {}

    DEFAULT_FLOW = 500.0  # veh/hr when no prediction available

    site_lookup = sites.set_index("site_id").to_dict("index")
    all_site_ids = list(site_lookup.keys())
    graph = {sid: [] for sid in all_site_ids}
    added_edges = set()

    def add_edge(a, b):
        if (a, b) in added_edges:
            return
        added_edges.add((a, b))
        a_info = site_lookup[a]
        b_info = site_lookup[b]
        flow_a = flow_dict.get(a, DEFAULT_FLOW)
        tt = calculate_travel_time(
            flow_a,
            a_info["lat"], a_info["lon"],
            b_info["lat"], b_info["lon"]
        )
        graph[a].append((b, tt))

    # --- Strategy 1: Road-name based connections ---
    road_to_sites = {}
    for _, row in sites.iterrows():
        sid = row["site_id"]
        for road in extract_road_names(str(row["location"])):
            road_to_sites.setdefault(road, []).append(sid)

    for road, road_sites in road_to_sites.items():
        if len(road_sites) < 2:
            continue
        for i in range(len(road_sites)):
            for j in range(len(road_sites)):
                if i == j:
                    continue
                a, b = road_sites[i], road_sites[j]
                if a not in site_lookup or b not in site_lookup:
                    continue
                a_info, b_info = site_lookup[a], site_lookup[b]
                dist = haversine_distance_km(
                    a_info["lat"], a_info["lon"],
                    b_info["lat"], b_info["lon"]
                )
                if dist <= MAX_EDGE_DISTANCE_KM:
                    add_edge(a, b)
                    add_edge(b, a)

    # --- Strategy 2: Proximity fallback ---
    for i, id_a in enumerate(all_site_ids):
        for id_b in all_site_ids[i + 1:]:
            if id_a not in site_lookup or id_b not in site_lookup:
                continue
            a_info = site_lookup[id_a]
            b_info = site_lookup[id_b]
            dist = haversine_distance_km(
                a_info["lat"], a_info["lon"],
                b_info["lat"], b_info["lon"]
            )
            if dist <= PROXIMITY_KM:
                add_edge(id_a, id_b)
                add_edge(id_b, id_a)

    # Sort each neighbour list by site_id ascending (tie-breaking from Part A spec)
    for sid in graph:
        graph[sid] = sorted(set(graph[sid]), key=lambda x: x[0])

    return graph


def get_average_flow(df: pd.DataFrame) -> dict:
    """Calculate average traffic flow (veh/hr) per site across all data."""
    v_cols = [c for c in df.columns if str(c).startswith("V") and str(c)[1:].isdigit()]
    flow_dict = {}
    for site_id, group in df.groupby("site_id"):
        avg_15min = group[v_cols].mean().mean()
        flow_dict[int(site_id)] = avg_15min * 4
    return flow_dict


def get_flow_for_time(df: pd.DataFrame, time_slot: int) -> dict:
    """
    Get average flow (veh/hr) per site for a specific 15-min time slot.
    time_slot: 0-95 (0=00:00, 32=08:00, 68=17:00)
    """
    v_col = f"V{time_slot:02d}"
    if v_col not in df.columns:
        return get_average_flow(df)
    flow_dict = {}
    for site_id, group in df.groupby("site_id"):
        avg_15min = group[v_col].mean()
        flow_dict[int(site_id)] = avg_15min * 4
    return flow_dict


if __name__ == "__main__":
    print("Loading SCATS data...")
    df = load_scats_data("/mnt/user-data/uploads/data/Scats Data October 2006.xls")
    sites = get_site_info(df)
    flow_dict = get_average_flow(df)

    print(f"Sites: {len(sites)}")
    graph = build_graph(sites, flow_dict)

    total_edges = sum(len(v) for v in graph.values())
    connected = [s for s in graph if len(graph[s]) > 0]
    print(f"Edges: {total_edges}, Connected sites: {len(connected)}/{len(sites)}")

    # BFS reachability from 2000
    from collections import deque
    visited, q = set(), deque([2000])
    while q:
        curr = q.popleft()
        if curr in visited: continue
        visited.add(curr)
        for n, _ in graph.get(curr, []): q.append(n)
    print(f"Sites reachable from 2000: {len(visited)} → {sorted(visited)}")
