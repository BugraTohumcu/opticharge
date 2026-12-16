"""T2: collect POIs from OpenStreetMap.

Output: data/raw/pois_YYYYMMDD.geojson (EPSG:4326 Point; osmid, category, name).
"""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import geopandas as gpd
import osmnx as ox
import pandas as pd
from osmnx._errors import InsufficientResponseError

from opticharge import config

log = logging.getLogger(__name__)

_COLUMNS = ["osmid", "category", "name", "geometry"]


def _empty() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {"osmid": [], "category": [], "name": []},
        geometry=gpd.GeoSeries([], crs=config.CRS_STORE),
        crs=config.CRS_STORE,
    )


def to_points(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Convert polygons/lines to points (representative_point in EPSG:32635).

    Output is EPSG:4326 Point. The point stays inside the polygon, unlike a centroid.
    """
    if gdf.empty:
        return gdf.copy()
    out = gdf.copy()
    if out.crs is None:
        out = out.set_crs(config.CRS_STORE)
    metric = out.to_crs(config.CRS_METRIC)
    metric["geometry"] = metric.geometry.representative_point()
    return metric.to_crs(config.CRS_STORE)


def _osmid_from_index(index: pd.Index) -> list[str]:
    # osmnx 2.x: MultiIndex (element, id) -> "way/123"
    if isinstance(index, pd.MultiIndex):
        return [f"{e}/{i}" for e, i in index]
    return [str(i) for i in index]


def fetch_pois(
    place: str = config.PLACE,
    poi_tags: dict | None = None,
) -> gpd.GeoDataFrame:
    """Query each category separately; empty categories are skipped."""
    poi_tags = poi_tags or config.POI_TAGS
    frames = []
    for category, tags in poi_tags.items():
        try:
            raw = ox.features.features_from_place(place, tags)
        except InsufficientResponseError:
            log.warning("POI category returned nothing: %s", category)
            continue
        if raw.empty:
            log.warning("POI category returned nothing: %s", category)
            continue
        part = raw.copy()
        part["osmid"] = _osmid_from_index(part.index)
        part["category"] = category
        if "name" not in part.columns:
            part["name"] = None
        frames.append(part[_COLUMNS])

    if not frames:
        return _empty()

    allp = gpd.GeoDataFrame(
        pd.concat(frames, ignore_index=True), geometry="geometry", crs=config.CRS_STORE
    )
    pts = to_points(allp)
    # Keep one row per osmid and category (an object may match two tags).
    pts = pts.drop_duplicates(subset=["osmid", "category"]).reset_index(drop=True)
    return pts[_COLUMNS]


def category_counts(pois: gpd.GeoDataFrame) -> pd.Series:
    counts = pois["category"].value_counts() if len(pois) else pd.Series(dtype=int)
    return counts.reindex(list(config.POI_WEIGHTS), fill_value=0)


def save_pois(pois: gpd.GeoDataFrame, out_dir: Path = config.DATA_RAW) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"pois_{date.today():%Y%m%d}.geojson"
    pois.to_file(path, driver="GeoJSON")
    return path


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    pois = fetch_pois()
    path = save_pois(pois)
    print(f"Written: {path}")
    print("Category counts:")
    print(category_counts(pois).to_string())
    if category_counts(pois).get("hospital", 0) == 0:
        print("WARNING: no hospitals found. Consider adding amenity=clinic.")


if __name__ == "__main__":
    main()
