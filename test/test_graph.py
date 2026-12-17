"""T1 tests: weighted centralities, POI scores and the strongly connected graph."""
import geopandas as gpd
import networkx as nx
import pytest
from shapely.geometry import Point

from opticharge.graph.build import add_centralities, add_poi_scores, build_graph


def toy():
    """Two routes from A to D: via B is short (1+1), via C is long (5+5).

    Every edge also has its reverse, so the graph is strongly connected.
    Coordinates are lon/lat near Bandirma, like a real OSM graph.
    """
    G = nx.MultiDiGraph(crs="EPSG:4326")
    coords = {"A": (27.970, 40.350), "B": (27.971, 40.350), "C": (27.970, 40.351), "D": (27.971, 40.351)}
    for n, (x, y) in coords.items():
        G.add_node(n, x=x, y=y)
    for u, v, t in [("A", "B", 1), ("B", "D", 1), ("A", "C", 5), ("C", "D", 5)]:
        G.add_edge(u, v, travel_time=t, length=t * 10)
        G.add_edge(v, u, travel_time=t, length=t * 10)
    return G


def test_betweenness_is_weighted():
    # Without weights B and C are symmetric; with travel_time all A-D traffic goes through B.
    G = add_centralities(toy())
    assert G.nodes["B"]["betweenness_c"] > G.nodes["C"]["betweenness_c"]


def test_centrality_attrs_are_float():
    G = add_centralities(toy())
    for _, d in G.nodes(data=True):
        for attr in ("degree_c", "betweenness_c", "closeness_c"):
            assert isinstance(d[attr], float)


def test_poi_score_is_higher_near_poi():
    # One supermarket exactly on node A: A must score higher than D (about 140 m away).
    pois = gpd.GeoDataFrame({"category": ["supermarket"]}, geometry=[Point(27.970, 40.350)], crs="EPSG:4326")
    G = add_poi_scores(toy(), pois)
    assert G.nodes["A"]["poi_score"] > G.nodes["D"]["poi_score"] > 0


@pytest.mark.network
def test_build_graph_is_strongly_connected():
    G_raw, G = build_graph()
    assert nx.is_strongly_connected(G)
    assert G.number_of_nodes() <= G_raw.number_of_nodes()
    assert all("travel_time" in d for *_, d in G.edges(data=True))
