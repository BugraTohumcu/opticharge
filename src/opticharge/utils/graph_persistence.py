import os
import osmnx as ox

data_dir_name = "data"

def graph_to_xlsx(g, drop_geometry = True):
    nodes_gdf, edges_gdf = ox.graph_to_gdfs(g)

    nodes_gdf_name = "network_node_summary.xlsx"
    edges_gdf_name  = "network_edge_summary.xlsx"

    cwd = os.getcwd()

    dest_node_summary = os.path.join(cwd, data_dir_name, nodes_gdf_name)
    dest_edge_summary = os.path.join(cwd, data_dir_name, edges_gdf_name)

    drop_col = ["geometry"] if drop_geometry else []
    nodes_gdf.drop(columns=drop_col).to_excel(dest_node_summary, index=False)
    edges_gdf.drop(columns=drop_col).to_excel(dest_edge_summary, index=False)

def graph_to_graphml(g, name:str):
    cwd = os.getcwd()

    dest = os.path.join(cwd, data_dir_name, name + ".graphml")
    ox.save_graphml(g, filepath=dest)
