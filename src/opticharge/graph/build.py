import networkx as nx
import osmnx as ox
from opticharge.utils.graph_summary import print_graph_summary
from opticharge.utils.graph_persistence import graph_to_xlsx, graph_to_graphml

place = "Bandırma, Balıkesir, Türkiye"

street_graph = ox.graph_from_place(place, network_type="drive")
print_graph_summary(street_graph, graph_name="Bandirma - Drive Network")

# get centrality scores
degree_centrality       = nx.degree_centrality(street_graph)
betweeness_centrality   = nx.betweenness_centrality(street_graph)
closeness_centrality    = nx.closeness_centrality(street_graph)

# TO DO: set poi scores
# set obtained scores
nx.set_node_attributes(street_graph, degree_centrality, "degree_c")
nx.set_node_attributes(street_graph, betweeness_centrality, "betweeness_c")
nx.set_node_attributes(street_graph, closeness_centrality, "closeness_c")

# save nodes and edges as xlsx
print("Save: Nodes and Edges")
nodes_gfd, edges_gdf = ox.graph_to_gdfs(street_graph)
graph_to_xlsx(street_graph)

# save graph
print("Save: Graph")
graph_to_graphml(street_graph, "street_map")