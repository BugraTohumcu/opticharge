import json
from pathlib import Path

import networkx as nx
import pandas as pd
import pytest
from shapely.geometry import box

from opticharge.data_sources.epdk import (
    existing_node_ids, filter_bandirma, parse_epdk, snap_to_nodes,
)

# Simple box standing in for the district (lon 27.8-28.2, lat 40.2-40.45)
DISTRICT = box(27.8, 40.2, 28.2, 40.45)


def _rec(no, adres, lat, lon, sockets=None):
    return {
        "sarjIstasyonuNo": no, "sarjIstasyonuAdi": no, "sarjAgiIsletmecisiUnvan": "X",
        "hizmetSekli": "HALKA_ACIK", "adres": adres, "enlem": lat, "boylam": lon,
        "soketler": sockets or [{"soketNo": "1", "soketTipi": "AC", "soketTuru": "AC_TYPE2", "soketGucu": "22"}],
    }


@pytest.fixture
def stations():
    raw = {"data": [
        _rec("A", "Merkez Mah. No:1 BANDIRMA / BALIKESİR", 40.3378, 27.9357),
        _rec("B", "Liman Cad. No:2 Bandırma / BALIKESİR", 39.7079, 27.9686),  # coordinates are in Balikesir city
        _rec("C", "Bandırma Caddesi No:3 Karesi / BALIKESİR", 40.3400, 27.9400),
        _rec("D", "Atatürk Cad. No:4 BANDIRMA / BALIKESİR", 40.33781, 27.93572),  # same node as A
    ]}
    return parse_epdk(raw)


def test_filter_bandirma_drops_wrong_district_and_bad_coords(stations):
    kept, dropped = filter_bandirma(stations, DISTRICT)
    assert set(kept["station_id"]) == {"A", "D"}
    assert dict(zip(dropped["station_id"], dropped["reason"])) == {
        "B": "outside_polygon", "C": "address",
    }


def test_filter_marks_bad_coords_first(stations):
    stations.loc[stations["station_id"] == "C", ["lat", "lon"]] = [0.0, 0.0]
    _, dropped = filter_bandirma(stations, DISTRICT)
    assert dict(zip(dropped["station_id"], dropped["reason"]))["C"] == "bad_coords"


def test_existing_nodes_unique(stations):
    kept, _ = filter_bandirma(stations, DISTRICT)
    G = _toy_graph({5: (27.9357, 40.3378), 7: (28.0, 40.4)}, [(5, 7)])
    snapped = snap_to_nodes(kept, G)
    # A and D snap to the same node and count once
    assert list(snapped["node_id"]) == [5, 5]
    assert existing_node_ids(snapped) == [5]
    df = pd.DataFrame({"node_id": [5, 5, 7], "service": ["HALKA_ACIK"] * 3})
    assert existing_node_ids(df) == [5, 7]


def test_existing_nodes_public_only():
    df = pd.DataFrame({"node_id": [1, 2], "service": ["HALKA_ACIK", "OZEL"]})
    assert existing_node_ids(df) == [1]
    assert existing_node_ids(df, public_only=False) == [1, 2]


def _toy_graph(nodes: dict, edges: list) -> nx.MultiDiGraph:
    """nodes: {id: (lon, lat)}; each edge is added in both directions."""
    G = nx.MultiDiGraph(crs="EPSG:4326")
    for n, (x, y) in nodes.items():
        G.add_node(n, x=x, y=y)
    for u, v in edges:
        G.add_edge(u, v, length=1.0)
        G.add_edge(v, u, length=1.0)
    return G


def test_snap_drops_far_stations():
    G = _toy_graph({1: (27.9357, 40.3378), 2: (27.9367, 40.3378)}, [(1, 2)])
    df = pd.DataFrame({"station_id": ["near", "far"], "lat": [40.3378, 40.40], "lon": [27.9357, 28.00]})
    out = snap_to_nodes(df, G, max_m=300)
    assert list(out["station_id"]) == ["near"]


def test_snap_keeps_station_near_road_far_from_node():
    # Straight road ~1.7 km long; the station is ~20 m from the road but ~850 m from both ends.
    G = _toy_graph({1: (27.90, 40.30), 2: (27.92, 40.30)}, [(1, 2)])
    df = pd.DataFrame({"station_id": ["mid"], "lat": [40.30018], "lon": [27.91]})
    out = snap_to_nodes(df, G, max_m=300)
    assert list(out["station_id"]) == ["mid"]
    assert out["snap_dist_m"].iloc[0] > 800
    assert out["node_id"].iloc[0] in (1, 2)


def test_parse_counts_dc_and_max_kw():
    dc = {"soketTipi": "DC", "soketTuru": "DC_CCS", "soketGucu": "180"}
    df = parse_epdk({"data": [_rec("X", "BANDIRMA / BALIKESİR", 40.3, 27.9, [dc, dc])]})
    row = df.iloc[0]
    assert bool(row["has_dc"]) is True
    assert row["max_kw"] == 180
    assert row["n_sockets"] == 2


SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "epdk_sarj_istasyonlari_20261215.json"


@pytest.mark.skipif(not SNAPSHOT.exists(), reason="15 December snapshot not available (gitignored)")
def test_real_snapshot_address_counts():
    df = parse_epdk(json.loads(SNAPSHOT.read_text(encoding="utf-8")))
    assert len(df) == 17394
    kept, dropped = filter_bandirma(df, box(27.0, 39.0, 29.0, 41.0))  # wide box: only the address filter applies
    assert len(kept) + (dropped["reason"] == "outside_polygon").sum() == 24
    assert (kept["service"] == "HALKA_ACIK").sum() >= 22
