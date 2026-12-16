import geopandas as gpd
import networkx as nx
import pandas as pd
import pytest
from shapely.geometry import Point

from opticharge.data_sources.population import (
    assign_demand, buffer_population, clip_to_graph, load_points,
)

LON, LAT = 27.970, 40.350  # 0.001 degrees of longitude is ~85 m


@pytest.fixture
def G():
    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=LON, y=LAT)
    g.add_node(2, x=LON + 0.01, y=LAT)
    g.add_node(3, x=LON + 0.005, y=LAT + 0.005)
    return g


@pytest.fixture
def csv(tmp_path):
    path = tmp_path / "pop.csv"
    pd.DataFrame(
        {
            "lat": [LAT, LAT, LAT, LAT + 0.1],
            "lon": [LON + 0.001, LON + 0.009, LON + 0.002, LON],
            "population": [1.0, 2.0, 4.0, 100.0],  # last point is ~11 km away
        }
    ).to_csv(path, index=False)
    return path


def test_clip_drops_points_outside_graph(G, csv):
    assert clip_to_graph(load_points(csv), G)["population"].sum() == pytest.approx(7)


def test_assign_demand_preserves_clipped_total(G, csv):
    d = assign_demand(G, csv)
    assert d.sum() == pytest.approx(7)
    assert d[1] == pytest.approx(5) and d[2] == pytest.approx(2) and d[3] == 0


def test_buffer_population_uses_meters(csv):
    node = gpd.GeoDataFrame(index=[1], geometry=[Point(LON, LAT)], crs="EPSG:4326")
    # 100 m reaches only the ~85 m point; 300 m also reaches the ~170 m one.
    assert buffer_population(node, csv, 100).iloc[0] == pytest.approx(1)
    assert buffer_population(node, csv, 300).iloc[0] == pytest.approx(5)


def test_buffer_population_zero_outside(csv):
    far = gpd.GeoDataFrame(index=[1], geometry=[Point(28.5, 40.0)], crs="EPSG:4326")
    assert buffer_population(far, csv, 300).iloc[0] == 0


def test_load_points_rejects_missing_column(tmp_path):
    path = tmp_path / "bad.csv"
    pd.DataFrame({"lat": [1], "lon": [2]}).to_csv(path, index=False)
    with pytest.raises(ValueError):
        load_points(path)
