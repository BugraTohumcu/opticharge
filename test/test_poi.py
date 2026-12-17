import pytest
from opticharge.graph.poi import euclidean_distance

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

