"""T5: one row per graph node with every feature the later steps need.

Output: data/processed/nodes.csv (see NODES_COLUMNS). Read by T6 (score), T7 (candidates),
T9 (demand_pop) and the maps.

Sources:
- graph.graphml (T1): lat/lon, degree, betweenness, closeness, poi_score
- pois_*.geojson (T2): n_<category> = POIs of that category within BUFFER_M
- population_nodes.csv (T4): population, demand_pop
"""
from __future__ import annotations

import geopandas as gpd
import pandas as pd

from opticharge import config

CATEGORIES = list(config.POI_WEIGHTS)  # supermarket, parking, hospital, fuel, school
NODES_COLUMNS = (
    ["node_id", "lat", "lon", "degree", "betweenness", "closeness", "poi_score"]
    + [f"n_{c}" for c in CATEGORIES]
    + ["population", "demand_pop"]
)

# graph attribute name -> column name
_GRAPH_ATTRS = {
    "degree_c": "degree",
    "betweenness_c": "betweenness",
    "closeness_c": "closeness",
    "poi_score": "poi_score",
}


def nodes_gdf(G) -> gpd.GeoDataFrame:
    """Graph nodes as points (EPSG:4326), index node_id, with the T1 attributes."""
    rows = {
        node_id: {
            "lat": float(d["y"]),
            "lon": float(d["x"]),
            **{col: float(d.get(attr, 0.0)) for attr, col in _GRAPH_ATTRS.items()},
        }
        for node_id, d in G.nodes(data=True)
    }
    df = pd.DataFrame.from_dict(rows, orient="index")
    df.index.name = "node_id"
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs=config.CRS_STORE)


def count_pois_within(
    nodes: gpd.GeoDataFrame,
    pois: gpd.GeoDataFrame,
    radius_m: float = config.BUFFER_M,
    categories: list[str] = CATEGORIES,
) -> pd.DataFrame:
    """Number of POIs of each category within radius_m of each node. Columns n_<cat>."""
    columns = [f"n_{c}" for c in categories]
    counts = pd.DataFrame(0, index=nodes.index, columns=columns)
    if pois.empty:
        return counts

    # Distances only make sense in metres, so both layers go to the metric CRS first.
    circles = nodes[[]].set_geometry(nodes.to_crs(config.CRS_METRIC).buffer(radius_m))
    pts = pois.to_crs(config.CRS_METRIC)
    pts = pts[pts["category"].isin(categories)]

    hits = gpd.sjoin(pts[["category", "geometry"]], circles, predicate="within")
    table = hits.groupby(["node_id", "category"]).size().unstack(fill_value=0)
    table.columns = [f"n_{c}" for c in table.columns]
    counts.update(table)
    return counts.astype(int)


def build_node_table(G, pois: gpd.GeoDataFrame, population: pd.DataFrame) -> pd.DataFrame:
    """Join graph attributes, POI counts and population into the nodes.csv layout.

    population: index node_id, columns population and demand_pop (T4 output).
    Nodes missing from a source get 0, so the table has no NaN.
    """
    nodes = nodes_gdf(G)
    table = (
        pd.DataFrame(nodes.drop(columns="geometry"))
        .join(count_pois_within(nodes, pois))
        .join(population[["population", "demand_pop"]])
        .fillna(0.0)
        .reset_index()
    )
    return table[NODES_COLUMNS]


def main() -> None:
    """graph.graphml + POIs + population_nodes.csv -> data/processed/nodes.csv."""
    from opticharge.graph.load import load_graph

    G = load_graph(config.GRAPH)
    pois = gpd.read_file(config.POI_FILE)
    population = pd.read_csv(config.POPULATION_NODES, index_col="node_id")

    table = build_node_table(G, pois, population)
    config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    table.to_csv(config.NODES_CSV, index=False)

    print(f"Written: {config.NODES_CSV} ({len(table)} nodes)")
    print(f"Total demand_pop: {table['demand_pop'].sum():,.0f}")
    has_poi = (table[[f"n_{c}" for c in CATEGORIES]].sum(axis=1) > 0).sum()
    print(f"Nodes with a POI within {config.BUFFER_M} m: {has_poi}")


if __name__ == "__main__":
    main()
