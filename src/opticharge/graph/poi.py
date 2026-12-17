import opticharge.config as cg
from opticharge.graph.load import load_graph 
import math
import opticharge.utils.graph_summary as gs
import geopandas as gpd
import osmnx as ox

def euclidean_distance(xi:float, yi:float, xj:float, yj:float) -> float:
    """
        sqrt((xi - xj)^2 + (yi - yj)^2)
    """
    x = (xi - xj) ** 2
    y = (yi - yj) ** 2

    d = math.sqrt(x + y)

    return d

def gaussian_decay(d: float, sigma: float) -> float:
    """
        g(d) = -d^2 / 2*sigma^2 \n
        f(d) = e^ g(d) \n
        **d**: distance between street_map and poi node calculated by euclidean_distance \n
        **sigma**: constant val for sensivity of scoring
    """

    if d < 0:
        raise ValueError("Distance must be positive value")
        
    if sigma <= 0:
        raise ValueError("Sigma must be positive value")

    inverse_variance_factor = 1 / (2 * (sigma **2))
    g:float = (-d ** 2) * inverse_variance_factor
    f:float = math.exp(g)

    return f;

def compute_poi_score(distance: float, category:str, sigma:float = cg.SIGMA) -> float:
    """
        Sij = Wj * fG(dij) \n
        socre = weight * gaussian_decay
    """

    gauss = gaussian_decay(distance, sigma)
    score = cg.POI_WEIGHTS[category] * gauss

    return score


poi_file = cg.DATA_RAW / "pois_20261215.geojson"
pois = gpd.read_file(poi_file)

street_map = load_graph(cg.STREET_MAP)

# x = longitude
# y = lantitude

# convert geometrises to CRS_METRIC system
pois_metric = pois.to_crs(cg.CRS_METRIC)

graph_metric = ox.projection.project_graph(
    G= street_map,
    to_crs=cg.CRS_METRIC
)


# get node attr xi yi
for id, data in graph_metric.nodes(data=True):
    print(f"id: {id} x: {data["x"]}, y: {data["y"]}")


# get poi cordinate xj, yj
point = pois.geometry.iloc[0]

print(graph_metric.graph["crs"])
print(pois_metric.crs)
print(pois_metric.head())

