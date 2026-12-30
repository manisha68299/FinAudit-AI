# Shapes of the data. Pydantic rejects anything that does not match.
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    name: str
    value: float


class Extraction(BaseModel):
    period: str = Field(pattern=r"^\d{4}(-Q[1-4])?$")
    line_items: list[LineItem] = Field(min_length=1)
