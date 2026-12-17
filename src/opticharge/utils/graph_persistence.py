from pathlib import Path

import osmnx as ox


def graph_to_xlsx(g, out_dir: Path, prefix: str, drop_geometry=True):
    """Write node and edge tables as <prefix>_nodes.xlsx and <prefix>_edges.xlsx."""
    out_dir.mkdir(parents=True, exist_ok=True)
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(g)

    drop_col = ["geometry"] if drop_geometry else []
    nodes_gdf.drop(columns=drop_col).to_excel(out_dir / f"{prefix}_nodes.xlsx", index=False)
    edges_gdf.drop(columns=drop_col).to_excel(out_dir / f"{prefix}_edges.xlsx", index=False)


def graph_to_graphml(g, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(g, filepath=path)
