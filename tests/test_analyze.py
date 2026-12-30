from app.services.anomaly_service import find_anomalies
from app.utils.period import prev_period


def test_previous_period():
    assert prev_period("2024-Q1") == "2023-Q4"
    assert prev_period("2024") == "2023"


def test_only_big_changes_are_flagged():
    found = find_anomalies("2024-Q4", {"COGS": 9100, "Revenue": 105},
                           {"COGS": 7200, "Revenue": 100})
    assert [(f["item"], f["risk"]) for f in found] == [("COGS", "Medium")]
