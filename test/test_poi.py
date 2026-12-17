import pytest
from opticharge.graph.poi import euclidean_distance, gaussian_decay

@pytest.mark.parametrize(
        "xi, yi, xj, yj, expected",
        [
            (0, 0, 3, 4, 5),
            (100, 200, 400, 600, 500),
            (100, 200, 100, 200, 0),
            (500, 600, 200, 200, 500),
            (-3, -4, 0, 0, 5),
            (0, 0, 1, 1, 1.41421356)
        ]
)
def test_should_calculate_d(xi, yi, xj, yj, expected):


    d = euclidean_distance(xi, yi, xj, yj)

    assert d == pytest.approx(expected)


@pytest.mark.parametrize(
        "distance, sigma, expected",
        [
            (0,	200, 1.000000),
            (100, 200, 0.882497),
        ]
)
def test_should_calc_gauss_decay(distance, sigma, expected):

    res = gaussian_decay(distance, sigma)

    assert res == pytest.approx(expected)

@pytest.mark.parametrize("sigma", [0, -1, -200])
def test_gaussian_invalid_sigma(sigma):
    with pytest.raises(ValueError):
        gaussian_decay(100, sigma)

@pytest.mark.parametrize("distance", [-3, -200])
def test_gaussian_invalid_distance(distance):
    with pytest.raises(ValueError):
        gaussian_decay(distance, 1)