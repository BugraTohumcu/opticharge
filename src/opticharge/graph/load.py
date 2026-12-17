"""Graph loading. Placeholder until T1 provides its own load_graph.

Custom attributes (degree_c, betweenness_c, closeness_c) are read from graphml as
strings, so node_dtypes converts them to float.
"""
from __future__ import annotations

from pathlib import Path

import osmnx as ox


def load_graph(path: Path):
    return ox.load_graphml(
        path,
        node_dtypes={"degree_c": float, "betweenness_c": float, "closeness_c": float, "poi_score": float},
    )
