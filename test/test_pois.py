import geopandas as gpd
from shapely.geometry import Point, Polygon

from opticharge.data_sources.pois import to_points


def _gdf(geoms):
    return gpd.GeoDataFrame(
        {"osmid": [f"way/{i}" for i in range(len(geoms))], "category": "parking", "name": None},
        geometry=geoms,
        crs="EPSG:4326",
    )


def test_to_points_converts_polygons_inside():
    # L-shaped polygon: its centroid may fall outside, representative_point must not.
    l_shape = Polygon(
        [(27.90, 40.30), (27.95, 40.30), (27.95, 40.301), (27.901, 40.301),
         (27.901, 40.35), (27.90, 40.35)]
    )
    square = Polygon([(28.0, 40.3), (28.001, 40.3), (28.001, 40.301), (28.0, 40.301)])
    out = to_points(_gdf([l_shape, square, Point(27.97, 40.34)]))
    assert (out.geometry.geom_type == "Point").all()
    assert out.crs.to_epsg() == 4326
    assert l_shape.covers(out.geometry.iloc[0])
    assert square.covers(out.geometry.iloc[1])
    assert out.geometry.iloc[2].equals_exact(Point(27.97, 40.34), 1e-6)


def test_to_points_empty():
    assert to_points(_gdf([])).empty
