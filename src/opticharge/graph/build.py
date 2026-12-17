"""T1: build the Bandirma drive network and score its nodes.

Run with: python -m opticharge.graph.build
Writes config.GRAPH_RAW (full network) and config.GRAPH (largest strongly
connected component with centralities and poi_score).
"""
import geopandas as gpd
import networkx as nx
import osmnx as ox

import opticharge.config as cfg
from opticharge.graph.poi import compute_node_poi_score
from opticharge.utils.graph_persistence import graph_to_graphml, graph_to_xlsx
from opticharge.utils.graph_summary import print_graph_summary


def build_graph(place: str = cfg.PLACE) -> tuple[nx.MultiDiGraph, nx.MultiDiGraph]:
    """Download the drive network and return (G_raw, G_scc).

    Both graphs have speed_kph and travel_time (seconds) on every edge.
    G_scc keeps only the largest strongly connected component, so every node
    can reach every other node: shortest paths and closeness are defined.
    """
    G_raw = ox.graph_from_place(place, network_type="drive")
    G_raw = ox.routing.add_edge_speeds(G_raw)
    G_raw = ox.routing.add_edge_travel_times(G_raw)
    G_scc = ox.truncate.largest_component(G_raw, strongly=True)
    return G_raw, G_scc


def add_centralities(G: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Write degree_c, betweenness_c, closeness_c on the nodes, weighted by travel_time."""
    # Betweenness and closeness need a simple DiGraph; for parallel edges keep the fastest one.
    D = ox.convert.to_digraph(G, weight="travel_time")

    degree = nx.degree_centrality(G)
    betweenness = nx.betweenness_centrality(D, weight="travel_time", normalized=True)
    closeness = nx.closeness_centrality(D, distance="travel_time")  # incoming direction

    nx.set_node_attributes(G, {n: float(v) for n, v in degree.items()}, "degree_c")
    nx.set_node_attributes(G, {n: float(v) for n, v in betweenness.items()}, "betweenness_c")
    nx.set_node_attributes(G, {n: float(v) for n, v in closeness.items()}, "closeness_c")
    return G


def add_poi_scores(G: nx.MultiDiGraph, pois: gpd.GeoDataFrame, sigma: float = cfg.SIGMA) -> nx.MultiDiGraph:
    """Write poi_score on the nodes (Gaussian-decayed, weighted POI sum; see graph/poi.py)."""
    # Distances must be in metres, so project both the graph and the POIs.
    G_metric = ox.projection.project_graph(G, to_crs=cfg.CRS_METRIC)
    pois_metric = pois.to_crs(cfg.CRS_METRIC)

    scores = {
        node_id: float(compute_node_poi_score(d["x"], d["y"], pois_metric, sigma))
        for node_id, d in G_metric.nodes(data=True)
    }
    nx.set_node_attributes(G, scores, "poi_score")
    return G


def main() -> None:
    G_raw, G = build_graph()
    print_graph_summary(G_raw, graph_name="Bandirma - raw drive network")
    print_graph_summary(G, graph_name="Bandirma - largest SCC")
    print(f"Dropped by SCC: {G_raw.number_of_nodes() - G.number_of_nodes()} nodes")

    print("Centralities (betweenness takes a few minutes)...")
    add_centralities(G)
    print("POI scores...")
    add_poi_scores(G, gpd.read_file(cfg.POI_FILE))

    print("Save: graphml + xlsx")
    graph_to_graphml(G_raw, cfg.GRAPH_RAW)
    graph_to_graphml(G, cfg.GRAPH)
    graph_to_xlsx(G, cfg.DATA_PROCESSED, "graph")  # team looks at nodes/edges in Excel


if __name__ == "__main__":
    main()
