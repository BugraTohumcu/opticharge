"""T4: population (Meta Data for Good, High Resolution Population Density Maps, Turkey 2020, HDX, CC BY 4.0).

Used because the WorldPop file server was unreachable. Input is a point CSV cut for the
district: lat, lon, population (people in a ~30 m cell per row).

- assign_demand: points outside the graph are dropped and each remaining point goes to
  its single nearest node, so every person is counted once.
- buffer_population: population within buffer_m of a node (for scoring only, overlaps).

All distances are computed in EPSG:32635 (metres).
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from opticharge import config


def load_points(path: Path) -> gpd.GeoDataFrame:
    """CSV -> Point GeoDataFrame (EPSG:32635). Missing or negative population counts as 0."""
    df = pd.read_csv(path)
    missing = {"lat", "lon", "population"} - set(df.columns)
    if missing:
        raise ValueError(f"Population CSV is missing columns: {sorted(missing)}")
    df["population"] = df["population"].fillna(0).clip(lower=0)
    pts = gpd.GeoDataFrame(
        df[["population"]],
        geometry=gpd.points_from_xy(df["lon"], df["lat"]),
        crs=config.CRS_STORE,
    )
    return pts.to_crs(config.CRS_METRIC)


def _graph_nodes(G) -> gpd.GeoDataFrame:
    ids = list(G.nodes)
    return gpd.GeoDataFrame(
        index=pd.Index(ids, name="node_id"),
        geometry=gpd.points_from_xy(
            [float(G.nodes[n]["x"]) for n in ids], [float(G.nodes[n]["y"]) for n in ids]
        ),
        crs=config.CRS_STORE,
    )


def _xy(gdf: gpd.GeoDataFrame) -> np.ndarray:
    return np.column_stack([gdf.geometry.x.to_numpy(), gdf.geometry.y.to_numpy()])


def clip_to_graph(
    points: gpd.GeoDataFrame, G, pad_m: float = config.BUFFER_M
) -> gpd.GeoDataFrame:
    """Drop points outside the convex hull of the nodes plus pad_m.

    Otherwise distant population would be assigned to edge nodes.
    """
    nodes = _graph_nodes(G).to_crs(config.CRS_METRIC)
    hull = nodes.geometry.union_all().convex_hull.buffer(pad_m)
    return points[points.within(hull)]


def assign_demand(G, source: Path) -> pd.Series:
    """demand_pop per node. The total equals the population of the clipped points.

    Indexed by every node_id in G; nodes without population get 0.
    """
    nodes = _graph_nodes(G).to_crs(config.CRS_METRIC)
    pts = clip_to_graph(load_points(source), G)
    demand = pd.Series(0.0, index=nodes.index, name="demand_pop")
    if pts.empty:
        return demand
    _, idx = cKDTree(_xy(nodes)).query(_xy(pts))
    demand[:] = np.bincount(idx, weights=pts["population"].to_numpy(), minlength=len(nodes))
    return demand


def buffer_population(
    points: gpd.GeoDataFrame, source: Path, buffer_m: float = config.BUFFER_M
) -> pd.Series:
    """Population within buffer_m of each point (indexed like points)."""
    pop = load_points(source)
    centers = _xy(points.to_crs(config.CRS_METRIC))
    if pop.empty:
        return pd.Series(0.0, index=points.index, name="population")
    values = pop["population"].to_numpy()
    hits = cKDTree(_xy(pop)).query_ball_point(centers, r=buffer_m)
    return pd.Series(
        [float(values[i].sum()) for i in hits], index=points.index, name="population"
    )


def main() -> None:
    """data/raw CSV + SCC graph -> data/processed/population_nodes.csv."""
    from opticharge.graph.load import load_graph

    source = config.POPULATION_CSV
    G = load_graph(config.DATA_PROCESSED / "graph.graphml")
    out = pd.DataFrame(
        {
            "population": buffer_population(_graph_nodes(G), source),
            "demand_pop": assign_demand(G, source),
        }
    )
    config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    path = config.DATA_PROCESSED / "population_nodes.csv"
    out.to_csv(path)
    raw, clipped = load_points(source), clip_to_graph(load_points(source), G)
    print(f"Written: {path}")
    print(f"CSV: {len(raw)} points, {raw['population'].sum():,.0f} people")
    print(f"Clipped: {len(clipped)} points, {clipped['population'].sum():,.0f} people")
    print(f"Total demand_pop: {out['demand_pop'].sum():,.0f}")


if __name__ == "__main__":
    main()
