import opticharge.config as cg
from opticharge.graph.load import load_graph 
import math
import geopandas as gpd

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

def compute_poi_score(
        distance: float, 
        category:str, 
        sigma:float = cg.SIGMA
) -> float:
    """
        Sij = Wj * fG(dij) \n
        socre = weight * gaussian_decay
    """

    gauss = gaussian_decay(distance, sigma)
    score = cg.POI_WEIGHTS[category] * gauss

    return score

def compute_node_poi_score(
    xi: float,
    yi: float,
    pois: gpd.GeoDataFrame,
    sigma: float = cg.SIGMA
) -> float:

    poi_score = 0.0

    for poi in pois.itertuples(index=False):
        distance = euclidean_distance(
            xi, yi,
            poi.geometry.x, poi.geometry.y
        )

        poi_score += compute_poi_score(
            distance, poi.category, sigma
        )

    return poi_score