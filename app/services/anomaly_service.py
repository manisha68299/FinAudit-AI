# Plain maths only. No AI decides what gets flagged.
from app.config import THRESHOLD


def risk_level(change: float) -> str:
    size = abs(change)
    if size > 0.30:
        return "High"
    return "Medium" if size > 0.20 else "Low"


def find_anomalies(period: str, current: dict, previous: dict) -> list[dict]:
    found = []
    for name, value in current.items():
        old = previous.get(name)
        if not old:  # new item or zero: percentage is not defined
            continue
        change = (value - old) / abs(old)
        if abs(change) > THRESHOLD:
            found.append(dict(
                period=period, item=name, change_pct=round(change * 100, 1),
                from_value=old, to_value=value, risk=risk_level(change)))
    return found
