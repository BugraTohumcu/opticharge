import networkx as nx
import pandas as pd
import pytest

from opticharge.analysis.network_metrics import (
    component_stats, degree_distribution, shortest_path_stats, top_k_table,
)


def _graph(edges, **extra):
    g = nx.MultiDiGraph()
    for u, v, t in edges:
        g.add_edge(u, v, travel_time=t, length=t * 10, **extra)
    return g


def test_component_stats_toy():
    # {1,2,3} and {4,5} are separate SCCs; 3→4 is a one-way bridge
    g = _graph([(1, 2, 1), (2, 3, 1), (3, 1, 1), (4, 5, 1), (5, 4, 1), (3, 4, 1)])
    s = component_stats(g)
    assert s["n_strong"] == 2 and s["n_weak"] == 1
    assert s["largest_scc_nodes"] == 3
    assert s["largest_scc_share"] == pytest.approx(0.6)
    assert s["dropped_nodes"] == 2


def test_degree_distribution_sums_to_n():
    g = _graph([(1, 2, 1), (2, 3, 1), (3, 1, 1), (1, 3, 1)])
    df = degree_distribution(g)
    assert df["count_total"].sum() == g.number_of_nodes()
    assert df["count_in"].sum() == g.number_of_nodes()
    assert df["count_out"].sum() == g.number_of_nodes()


def test_shortest_path_stats_cycle():
    g = _graph([(1, 2, 10), (2, 3, 10), (3, 1, 10)])
    s = shortest_path_stats(g)
    assert s["n_pairs"] == 6
    assert s["avg_time_s"] == pytest.approx(15)  # (10+20) * 3 / 6
    assert s["diameter_time_s"] == 20
    assert s["avg_length_m"] == pytest.approx(150)


def test_top_k_table_street_names():
    g = nx.MultiDiGraph()
    g.add_edge(1, 2, name="Atatürk Cd.")
    g.add_node(3)
    nodes = pd.DataFrame(
        {"node_id": [1, 2, 3], "degree": [3, 2, 1], "betweenness": [0.1, 0.5, 0.2],
         "closeness": [0.3, 0.2, 0.1], "poi_score": [1.0, 3.0, 2.0]}
    )
    t = top_k_table(nodes, k=2, G=g)
    assert len(t) == 8
    top_btw = t[(t.metric == "betweenness") & (t["rank"] == 1)].iloc[0]
    assert top_btw["node_id"] == 2 and top_btw["street"] == "Atatürk Cd."
