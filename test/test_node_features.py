import geopandas as gpd
import networkx as nx
import pandas as pd
from shapely.geometry import Point

from opticharge import config
from opticharge.features.node_features import (
    NODES_COLUMNS,
    build_node_table,
    count_pois_within,
    nodes_gdf,
)

# Node 1 sits at (500000, 4470000) m in EPSG:32635 (Bandırma area); node 2 is 1 km north.
X0, Y0 = 500_000, 4_470_000


def _to_lonlat(x, y):
    p = gpd.GeoSeries([Point(x, y)], crs=config.CRS_METRIC).to_crs(config.CRS_STORE).iloc[0]
    return p.x, p.y


def toy_graph():
    G = nx.MultiDiGraph(crs=config.CRS_STORE)
    for node_id, (x, y) in {1: (X0, Y0), 2: (X0, Y0 + 1000)}.items():
        lon, lat = _to_lonlat(x, y)
        G.add_node(
            node_id, x=lon, y=lat,
            degree_c=0.5, betweenness_c=0.1 * node_id, closeness_c=0.2, poi_score=1.5,
        )
    G.add_edge(1, 2, travel_time=60.0, length=1000.0)
    G.add_edge(2, 1, travel_time=60.0, length=1000.0)
    return G


def pois_at(offsets_and_categories):
    """POIs placed `dx` metres east of node 1."""
    rows = [
        {"osmid": f"node/{i}", "category": cat, "name": cat, "geometry": Point(X0 + dx, Y0)}
        for i, (dx, cat) in enumerate(offsets_and_categories)
    ]
    df = pd.DataFrame(rows, columns=["osmid", "category", "name", "geometry"])
    return gpd.GeoDataFrame(df, geometry="geometry", crs=config.CRS_METRIC).to_crs(config.CRS_STORE)


def test_nodes_gdf_reads_graph_attributes():
    nodes = nodes_gdf(toy_graph())
    assert list(nodes.index) == [1, 2]
    assert nodes.loc[2, "betweenness"] == 0.2
    assert nodes.crs == config.CRS_STORE


def test_poi_count_uses_metres():
    # 200 m away -> inside 300 m, 400 m away -> outside.
    counts = count_pois_within(nodes_gdf(toy_graph()), pois_at([(200, "fuel"), (400, "fuel")]), 300, ["fuel"])
    assert counts.loc[1, "n_fuel"] == 1
    assert counts.loc[2, "n_fuel"] == 0


def test_poi_count_per_category():
    pois = pois_at([(50, "hospital"), (100, "school"), (150, "school")])
    counts = count_pois_within(nodes_gdf(toy_graph()), pois, 300, ["hospital", "school", "fuel"])
    assert counts.loc[1].to_dict() == {"n_hospital": 1, "n_school": 2, "n_fuel": 0}


def test_node_table_has_all_nodes_no_nan():
    G = toy_graph()
    # Population is known only for node 1; node 2 must become 0, not NaN.
    population = pd.DataFrame({"population": [120.0], "demand_pop": [80.0]}, index=pd.Index([1], name="node_id"))
    df = build_node_table(G, pois_at([]), population)
    assert len(df) == G.number_of_nodes()
    assert not df.isna().any().any()
    assert list(df.columns) == NODES_COLUMNS
    assert df.set_index("node_id").loc[2, "demand_pop"] == 0
