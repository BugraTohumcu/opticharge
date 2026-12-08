import networkx as nx


def print_graph_summary(g:nx.Graph, graph_name:str):
    print(32 * "-")
    print(f"{graph_name} Summary")
    print(f"n_nodes: {g.number_of_nodes()}, n_edges: {g.number_of_edges()}")
    print(32 * "-")
