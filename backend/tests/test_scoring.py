import pytest
from app.scoring.service import route


@pytest.mark.parametrize("score,risk", [
    (0, "low"), (0.19, "low"), (0.2, "medium"),
    (0.79, "medium"), (0.8, "high"), (1, "high"),
])
def test_inclusive_routing_thresholds(score, risk):
    assert route(score, [0.2, 0.8]) == risk


@pytest.mark.parametrize("thresholds", [[-0.1, 0.8], [0.8, 0.2], [0.2, 1.1]])
def test_invalid_routing_configuration_is_rejected(thresholds):
    with pytest.raises(ValueError, match="Invalid versioned routing thresholds"):
        route(0.5, thresholds)
