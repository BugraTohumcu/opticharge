"""Single source for constants and file paths.

Modules import them from here instead of hard-coding values.
"""
from __future__ import annotations

from pathlib import Path

# --- Paths ---
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
FIGURES = OUTPUTS / "figures"
MAPS = OUTPUTS / "maps"
GRAPH_RAW = DATA_PROCESSED / "graph_raw.graphml"  # full drive network (T1)
GRAPH = DATA_PROCESSED / "graph.graphml"  # largest SCC with centralities and poi_score (T1)
POI_FILE = DATA_RAW / "pois_20261215.geojson"  # T2 output
POPULATION_NODES = DATA_PROCESSED / "population_nodes.csv"  # T4 output
NODES_CSV = DATA_PROCESSED / "nodes.csv"  # T5 output: one row per node, all features

# --- Place and coordinate systems ---
PLACE = "Bandırma, Balıkesir, Türkiye"
CRS_METRIC = "EPSG:32635"  # buffers, spacing, matching, centroids (metres)
CRS_STORE = "EPSG:4326"  # storage in files
SEED = 42

# --- POI ---
# Keys must match POI_WEIGHTS (test_poi_keys_match).
POI_TAGS: dict[str, dict[str, str | list[str]]] = {
    "supermarket": {"shop": ["supermarket", "mall"]},
    "parking": {"amenity": "parking"},
    "hospital": {"amenity": "hospital"},
    "fuel": {"amenity": "fuel"},
    "school": {"amenity": "school"},
}
POI_WEIGHTS = {"supermarket": 3, "parking": 3, "hospital": 2, "fuel": 2, "school": 1}
BUFFER_M = 300
SIGMA    = 150

# --- Population (Meta 2020 point CSV: lat, lon, population) ---
POPULATION_CSV = DATA_RAW / "bandirma_pop_meta_2020_ilce.csv"

# --- Scoring ---
WEIGHT_SCHEMES = {
    "ahp": {"btw": 0.256, "clo": 0.110, "poi": 0.540, "pop": 0.094},
    "equal": {"btw": 0.25, "clo": 0.25, "poi": 0.25, "pop": 0.25},
    "team": {"btw": 0.40, "clo": 0.20, "poi": 0.30, "pop": 0.10},
}
AHP_MATRIX = [  # order: btw, clo, poi, pop
    [1, 2, 1 / 2, 3],
    [1 / 2, 1, 1 / 5, 1],
    [2, 5, 1, 6],
    [1 / 3, 1, 1 / 6, 1],
]

# --- Candidates and models ---
N_CANDIDATES = 150
MIN_SPACING_M = 400
COVER_R_S = 300
R_SWEEP_S = [180, 300, 420, 600]
P_SWEEP = [5, 10, 15, 20, 25, 30, 40]
K_NEW = [3, 5, 10]
MATCH_RADII_M = [500, 1000]
SNAP_MAX_M = 300  # station kept if within this distance of a road edge (T3)
SOLVER_TIME_LIMIT_S = 600

# --- EPDK ---
EPDK_URL = "https://apigateway.epdk.gov.tr/sarjIstasyonlari"
EPDK_TIMEOUT_S = 120
