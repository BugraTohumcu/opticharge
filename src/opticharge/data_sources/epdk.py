"""T3: existing charging stations from EPDK.

Service: GET https://apigateway.epdk.gov.tr/sarjIstasyonlari with a JSON body ({} = all).
Rate limit: one unfiltered query per hour, so an existing snapshot is reused.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import date
from pathlib import Path

import geopandas as gpd
import numpy as np
import osmnx as ox
import pandas as pd
import requests
from shapely.geometry import Point

from opticharge import config

log = logging.getLogger(__name__)

# EPDK addresses end with "district / province"; letter case and dotted/dotless i vary.
_BANDIRMA_RE = re.compile(r"band[ıiİI]rma\s*/\s*bal[ıiİI]kes", re.IGNORECASE)
# Rough bounding box of Turkey; points outside it or at 0 are "bad_coords".
_TR_LAT = (35.5, 42.5)
_TR_LON = (25.5, 45.0)

STATION_COLUMNS = [
    "station_id", "name", "operator", "service", "lat", "lon",
    "n_sockets", "max_kw", "has_dc", "address",
]


def snapshot_path(day: date | None = None) -> Path:
    day = day or date.today()
    return config.DATA_RAW / f"epdk_sarj_istasyonlari_{day:%Y%m%d}.json"


def fetch_epdk(out_path: Path) -> Path:
    """Save the raw response. No request is made if the snapshot already exists."""
    out_path = Path(out_path)
    if out_path.exists():
        log.info("Snapshot exists, EPDK was not queried: %s", out_path)
        return out_path
    resp = requests.get(config.EPDK_URL, json={}, timeout=config.EPDK_TIMEOUT_S)
    resp.raise_for_status()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(resp.text, encoding="utf-8")
    return out_path


def _to_float(value) -> float:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return float("nan")


def parse_epdk(raw: dict) -> pd.DataFrame:
    rows = []
    for rec in raw.get("data") or []:
        sockets = rec.get("soketler") or []
        powers = [_to_float(s.get("soketGucu")) for s in sockets]
        powers = [p for p in powers if not np.isnan(p)]
        has_dc = any(
            str(s.get("soketTipi", "")).upper() == "DC"
            or str(s.get("soketTuru", "")).upper().startswith("DC")
            for s in sockets
        )
        rows.append(
            {
                "station_id": rec.get("sarjIstasyonuNo"),
                "name": rec.get("sarjIstasyonuAdi"),
                "operator": rec.get("sarjAgiIsletmecisiUnvan"),
                "service": rec.get("hizmetSekli"),
                "lat": _to_float(rec.get("enlem")),
                "lon": _to_float(rec.get("boylam")),
                "n_sockets": len(sockets),
                "max_kw": max(powers) if powers else float("nan"),
                "has_dc": has_dc,
                "address": rec.get("adres") or "",
            }
        )
    return pd.DataFrame(rows, columns=STATION_COLUMNS)


def _bad_coords(lat: float, lon: float) -> bool:
    if np.isnan(lat) or np.isnan(lon) or lat == 0 or lon == 0:
        return True
    return not (_TR_LAT[0] <= lat <= _TR_LAT[1] and _TR_LON[0] <= lon <= _TR_LON[1])


def get_district_polygon(place: str = config.PLACE):
    """District polygon (EPSG:4326). Requires network access."""
    return ox.geocode_to_gdf(place).geometry.iloc[0]


def filter_bandirma(
    df: pd.DataFrame, district_polygon
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (kept, dropped). dropped.reason is bad_coords, address or outside_polygon."""
    reasons = []
    for _, r in df.iterrows():
        if _bad_coords(r["lat"], r["lon"]):
            reasons.append("bad_coords")
        elif not _BANDIRMA_RE.search(r["address"] or ""):
            reasons.append("address")
        elif not district_polygon.covers(Point(r["lon"], r["lat"])):
            reasons.append("outside_polygon")
        else:
            reasons.append(None)
    reason = pd.Series(reasons, index=df.index, dtype=object)
    kept = df[reason.isna()].copy()
    dropped = df[reason.notna()].copy()
    dropped["reason"] = reason[reason.notna()]
    for _, r in dropped.iterrows():
        log.warning("EPDK record excluded: %s (%s)", r["station_id"], r["reason"])
    return kept, dropped


def road_dist_m(df: pd.DataFrame, G) -> np.ndarray:
    """Distance (m) from each station to the nearest road edge, measured in EPSG:32635."""
    Gp = ox.project_graph(G, to_crs=config.CRS_METRIC)
    pts = gpd.GeoSeries(
        gpd.points_from_xy(df["lon"], df["lat"]), crs=config.CRS_STORE
    ).to_crs(config.CRS_METRIC)
    _, dists = ox.distance.nearest_edges(
        Gp, X=pts.x.to_numpy(), Y=pts.y.to_numpy(), return_dist=True
    )
    return np.asarray(dists, dtype=float)


def snap_to_nodes(
    df: pd.DataFrame, G, max_m: float = config.SNAP_MAX_M
) -> pd.DataFrame:
    """Snap each station to its nearest node.

    A station is kept if it lies within max_m of a road edge. The gate uses the road,
    not the node: on intercity roads intersections are far apart, so a station 25 m
    from the road can be 800 m from the nearest intersection. snap_dist_m is still the
    distance to the chosen node. Dropped stations are logged.
    """
    if df.empty:
        return df.assign(node_id=pd.Series(dtype="int64"), snap_dist_m=pd.Series(dtype=float))
    node_ids, dists = ox.distance.nearest_nodes(
        G, X=df["lon"].to_numpy(), Y=df["lat"].to_numpy(), return_dist=True
    )
    out = df.copy()
    out["node_id"] = np.asarray(node_ids)
    out["snap_dist_m"] = np.asarray(dists, dtype=float)
    road = road_dist_m(out, G)
    too_far = pd.Series(road > max_m, index=out.index)
    for (_, r), d in zip(out[too_far].iterrows(), road[too_far.to_numpy()]):
        log.warning(
            "Station too far from any road, dropped: %s (%.0f m to road, %.0f m to node)",
            r["station_id"], d, r["snap_dist_m"],
        )
    for (_, r), d in zip(out[~too_far].iterrows(), road[~too_far.to_numpy()]):
        if r["snap_dist_m"] > max_m:
            log.info(
                "Station kept, near a road but far from a node: %s (%.0f m to road, %.0f m to node)",
                r["station_id"], d, r["snap_dist_m"],
            )
    return out[~too_far].reset_index(drop=True)


def existing_node_ids(stations: pd.DataFrame, public_only: bool = True) -> list[int]:
    """Sorted list of unique node_id values."""
    s = stations
    if public_only:
        s = s[s["service"] == "HALKA_ACIK"]
    return sorted({int(n) for n in s["node_id"]})


def build_stations(snapshot: Path, G, district_polygon) -> pd.DataFrame:
    """Raw snapshot -> stations.csv schema, snapped to graph nodes."""
    raw = json.loads(Path(snapshot).read_text(encoding="utf-8"))
    df = parse_epdk(raw)
    log.info("EPDK total records: %d", len(df))
    kept, dropped = filter_bandirma(df, district_polygon)
    log.info("District filter: %d kept, %d dropped (%s)", len(kept), len(dropped),
             dropped["reason"].value_counts().to_dict() if len(dropped) else {})
    return snap_to_nodes(kept, G)


def main(snapshot: Path | None = None) -> None:
    from opticharge.graph.load import load_graph  # T1 output

    logging.basicConfig(level=logging.INFO)
    snapshot = Path(snapshot) if snapshot else snapshot_path()
    fetch_epdk(snapshot)
    G = load_graph(config.DATA_PROCESSED / "graph.graphml")
    stations = build_stations(snapshot, G, get_district_polygon())
    config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    out = config.DATA_PROCESSED / "stations.csv"
    stations.to_csv(out, index=False)
    public = stations[stations["service"] == "HALKA_ACIK"]
    print(f"Written: {out}")
    print(f"Stations: {len(stations)}, public: {len(public)}, "
          f"unique nodes: {len(existing_node_ids(stations))}")


if __name__ == "__main__":
    import sys

    main(sys.argv[1] if len(sys.argv) > 1 else None)
