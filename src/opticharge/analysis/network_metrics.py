"""T11: basic network metrics from Proposal Section 6.

This module only builds DataFrames/dicts and writes CSV/JSON; it does not plot.
"""
from __future__ import annotations

import json
from pathlib import Path

import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd

from opticharge import config


def component_stats(G_raw) -> dict:
    """G_raw: graph before SCC filtering. Returns component counts and largest SCC size."""
    n = G_raw.number_of_nodes()
    strong = list(nx.strongly_connected_components(G_raw))
    largest = max((len(c) for c in strong), default=0)
    return {
        "n_nodes": n,
        "n_weak": nx.number_weakly_connected_components(G_raw),
        "n_strong": len(strong),
        "largest_scc_nodes": largest,
        "largest_scc_share": largest / n if n else float("nan"),
        "dropped_nodes": n - largest,
    }


def degree_distribution(G) -> pd.DataFrame:
    """Node count for each degree value (in, out and total)."""
    indeg = pd.Series(dict(G.in_degree())).value_counts()
    outdeg = pd.Series(dict(G.out_degree())).value_counts()
    total = pd.Series(dict(G.degree())).value_counts()
    idx = sorted(set(indeg.index) | set(outdeg.index) | set(total.index))
    df = pd.DataFrame(
        {
            "degree": idx,
            "count_in": [int(indeg.get(d, 0)) for d in idx],
            "count_out": [int(outdeg.get(d, 0)) for d in idx],
            "count_total": [int(total.get(d, 0)) for d in idx],
        }
    )
    return df


def _pair_stats(D: nx.DiGraph, weight: str) -> tuple[float, float, int]:
    total, longest, pairs = 0.0, 0.0, 0
    for src, dist in nx.all_pairs_dijkstra_path_length(D, weight=weight):
        for dst, d in dist.items():
            if dst == src:
                continue
            total += d
            pairs += 1
            if d > longest:
                longest = d
    return (total / pairs if pairs else float("nan")), longest, pairs


def shortest_path_stats(G, weight: str = "travel_time") -> dict:
    """Shortest path statistics over all directed node pairs of the SCC.

    avg_time_s / diameter_time_s: weighted by `weight` (travel_time, seconds).
    avg_length_m: same pairs, averaged over the shortest *distance* (length, metres).
    G should be strongly connected, otherwise unreachable pairs are not counted.
    """
    D_time = ox.convert.to_digraph(G, weight=weight)
    avg_t, diam_t, pairs = _pair_stats(D_time, weight)
    D_len = ox.convert.to_digraph(G, weight="length")
    avg_l, _, _ = _pair_stats(D_len, "length")
    return {
        "avg_time_s": avg_t,
        "diameter_time_s": diam_t,
        "avg_length_m": avg_l,
        "n_pairs": pairs,
    }


def nodes_from_graph(G) -> pd.DataFrame:
    """Table built from node attributes (T1 output: degree_c, betweenness_c, closeness_c)."""
    rows = []
    for nid, d in G.nodes(data=True):
        rows.append(
            {
                "node_id": nid,
                "lat": float(d["y"]),
                "lon": float(d["x"]),
                "degree": float(d.get("degree_c", np.nan)),
                "betweenness": float(d.get("betweenness_c", np.nan)),
                "closeness": float(d.get("closeness_c", np.nan)),
                "poi_score": float(d.get("poi_score", np.nan)),
            }
        )
    return pd.DataFrame(rows)


def _street_name(G, node) -> str:
    names = []
    for _, _, d in list(G.out_edges(node, data=True)) + list(G.in_edges(node, data=True)):
        n = d.get("name")
        if isinstance(n, list):
            names.extend(n)
        elif n:
            names.append(n)
    return ", ".join(dict.fromkeys(names)) if names else ""


def top_k_table(nodes: pd.DataFrame, k: int = 10, G=None) -> pd.DataFrame:
    """Top k nodes for each centrality, with nearby street names if G is given."""
    frames = []
    for metric in ("degree", "betweenness", "closeness", "poi_score"):
        top = nodes.nlargest(k, metric)[["node_id", metric]].copy()
        top.columns = ["node_id", "value"]
        top.insert(0, "metric", metric)
        top.insert(1, "rank", range(1, len(top) + 1))
        if G is not None:
            top["street"] = [_street_name(G, n) for n in top["node_id"]]
        frames.append(top)
    return pd.concat(frames, ignore_index=True)


def run_all(G_raw, G, out_dir: Path = config.OUTPUTS / "metrics") -> dict:
    """Compute all metrics and write the CSV/JSON files used for plotting."""
    out_dir.mkdir(parents=True, exist_ok=True)
    comp = component_stats(G_raw)
    sp = shortest_path_stats(G)
    deg = degree_distribution(G)
    nodes = nodes_from_graph(G)
    top = top_k_table(nodes, 10, G)

    (out_dir / "component_stats.json").write_text(json.dumps(comp, indent=2), encoding="utf-8")
    (out_dir / "shortest_path_stats.json").write_text(json.dumps(sp, indent=2), encoding="utf-8")
    deg.to_csv(out_dir / "degree_distribution.csv", index=False)
    nodes.to_csv(out_dir / "centrality_nodes.csv", index=False)  # input for histograms and maps
    top.to_csv(out_dir / "top_k_table.csv", index=False)
    return {"components": comp, "shortest_path": sp, "n_nodes": len(nodes)}


def main() -> None:
    from opticharge.graph.load import load_graph

    G_raw = load_graph(config.DATA_PROCESSED / "graph_raw.graphml")
    G = load_graph(config.DATA_PROCESSED / "graph.graphml")
    res = run_all(G_raw, G)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
