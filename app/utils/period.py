import re


def prev_period(period: str) -> str:
    """2024-Q4 -> 2024-Q3, 2024-Q1 -> 2023-Q4, 2024 -> 2023."""
    match = re.fullmatch(r"(\d{4})(?:-Q([1-4]))?", period)
    if not match:
        raise ValueError("Period must look like 2024-Q4 or 2024")
    year, quarter = int(match[1]), match[2]
    if quarter is None:
        return str(year - 1)
    return f"{year - 1}-Q4" if quarter == "1" else f"{year}-Q{int(quarter) - 1}"
