import networkx as nx
import osmnx as ox
import geopandas as gpd
import opticharge.config as cfg
from opticharge.graph.poi import compute_node_poi_score 
from opticharge.utils.graph_summary import print_graph_summary
from opticharge.utils.graph_persistence import graph_to_xlsx, graph_to_graphml


def compute_graph_poi_scores(
    graph_metric: nx.MultiDiGraph,
    pois_metric: gpd.GeoDataFrame,
    sigma: float = cfg.SIGMA
) -> dict[int, float]:
    
    scores = {}

    for node_id, data in graph_metric.nodes(data=True):
        poi_score = compute_node_poi_score(
            data["x"], data["y"], pois_metric, sigma
        )

        scores[node_id] = poi_score

    return scores

place = cfg.PLACE

street_graph = ox.graph_from_place(place, network_type="drive")
print_graph_summary(street_graph, graph_name="Bandirma - Drive Network")

# get centrality scores
degree_centrality       = nx.degree_centrality(street_graph)
betweeness_centrality   = nx.betweenness_centrality(street_graph)
closeness_centrality    = nx.closeness_centrality(street_graph)

poi_file = cfg.DATA_RAW / "pois_20261215.geojson"
pois     = gpd.read_file(poi_file)

pois_metric     = pois.to_crs(cfg.CRS_METRIC)
graph_metric    = ox.projection.project_graph(
            street_graph, 
            to_crs=cfg.CRS_METRIC
        )

poi_scores = compute_graph_poi_scores(
    graph_metric,
    pois_metric,
    cfg.SIGMA,
)


# set obtained scores
nx.set_node_attributes(street_graph, degree_centrality, "degree_c")
nx.set_node_attributes(street_graph, betweeness_centrality, "betweeness_c")
nx.set_node_attributes(street_graph, closeness_centrality, "closeness_c")
nx.set_node_attributes(street_graph, poi_scores, "poi_score")


# save nodes and edges as xlsx
print("Save: Nodes and Edges")
nodes_gfd, edges_gdf = ox.graph_to_gdfs(street_graph)
graph_to_xlsx(street_graph)

# save graph
print("Save: Graph")
graph_to_graphml(street_graph, "street_map")