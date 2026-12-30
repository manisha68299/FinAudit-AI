"""Company flow: any CSV -> confirmed rows -> compare -> explain -> memo."""
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from google.genai import types
from pydantic import BaseModel
from sqlalchemy import JSON, DateTime, String, Text, UniqueConstraint, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.config import GEMINI_MODEL
from app.database import Base, Session
from app.dependencies import get_db
from app.services import gemini_service
from app.services.anomaly_service import risk_level

router = APIRouter(prefix="/company")


class CompanyStatement(Base):
    __tablename__ = "company_statements"
    __table_args__ = (UniqueConstraint("company", "period"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company: Mapped[str] = mapped_column(String(100))
    period: Mapped[str] = mapped_column(String(30))
    rows: Mapped[list] = mapped_column(JSON)


class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    company: Mapped[str] = mapped_column(String(100))
    result: Mapped[dict] = mapped_column(JSON)
    memo: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Labels(BaseModel):
    labels: list[str]
    known: list[str] = []


class Row(BaseModel):
    original: str
    name: str
    value: float


class StatementIn(BaseModel):
    company: str
    period: str
    rows: list[Row]


class CompareIn(BaseModel):
    company: str
    previous: str
    current: str
    threshold: float = 0.15


@router.post("/normalize")
async def normalize(body: Labels):
    # only the labels go to Gemini here, so it cannot change any number
    prompt = f"""Map each financial label to a short standard name. Reuse a name
from KNOWN when the meaning is the same. Keep different items different.
Return only a JSON object: {{"original label": "standard name"}}.
KNOWN: {json.dumps(body.known)}
LABELS: {json.dumps(body.labels)}"""
    try:
        reply = await gemini_service.client().aio.models.generate_content(
            model=GEMINI_MODEL, contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"))
        return json.loads(reply.text)
    except Exception as error:
        raise HTTPException(502, f"Gemini failed: {error}")


@router.post("/statements")
async def save(body: StatementIn, db: AsyncSession = Depends(get_db)):
    company, period = body.company.strip(), body.period.strip()
    names = [r.name.strip().lower() for r in body.rows]
    if not (company and period and names):
        raise HTTPException(400, "Company, period and rows are required")
    if len(names) != len(set(names)):
        raise HTTPException(400, "Each standard name must appear only once")
    await db.execute(delete(CompanyStatement).where(
        CompanyStatement.company == company, CompanyStatement.period == period))
    db.add(CompanyStatement(company=company, period=period,
                            rows=[r.model_dump() for r in body.rows]))
    await db.commit()
    return {"saved": len(names)}


@router.get("/statements")
async def statements(db: AsyncSession = Depends(get_db)):
    items = await db.scalars(select(CompanyStatement).order_by(CompanyStatement.period))
    return [{"company": s.company, "period": s.period, "rows": s.rows} for s in items]


@router.post("/compare")
async def compare(body: CompareIn, db: AsyncSession = Depends(get_db)):
    if body.previous == body.current:
        raise HTTPException(400, "Choose two different periods")
    found = await db.scalars(select(CompanyStatement).where(
        CompanyStatement.company == body.company,
        CompanyStatement.period.in_([body.previous, body.current])))
    data = {s.period: {r["name"].strip().lower(): r for r in s.rows} for s in found}
    if len(data) != 2:
        raise HTTPException(404, "Both statements must be saved first")

    old, new = data[body.previous], data[body.current]
    rows = []
    for key in old.keys() & new.keys():
        before, after = old[key]["value"], new[key]["value"]
        change = (after - before) / abs(before) if before else None
        flagged = change is not None and abs(change) > body.threshold
        rows.append({
            "item": new[key]["name"], "previous": before, "current": after,
            "change_pct": None if change is None else round(change * 100, 1),
            "risk": risk_level(change) if flagged else "Not flagged"})
    result = {
        "previous": body.previous, "current": body.current,
        "rows": sorted(rows, key=lambda r: r["item"]),
        "unmatched": sorted([old.get(k, new.get(k))["name"] for k in old.keys() ^ new.keys()])}
    review = Review(company=body.company, result=result)
    db.add(review)
    await db.commit()
    return {"id": review.id, **result}


@router.post("/reviews/{review_id}/{kind}")
async def write(review_id: int, kind: str, item: str | None = None, db: AsyncSession = Depends(get_db)):
    review = await db.get(Review, review_id)
    if not review or kind not in ("explain", "memo"):
        raise HTTPException(404, "Run the comparison first")
    task = ("Explain each flagged item: what changed, why it may be unusual, what to verify."
            if kind == "explain" else
            "Write a draft audit memo in markdown: Executive Summary, Findings, "
            "Risk Assessment, Recommended Actions. Mention unmatched items.")
    facts = {**review.result, "company": review.company,
             "rows": [r for r in review.result["rows"]
                      if r["risk"] != "Not flagged" and (not item or r["item"] == item)]}
    prompt = f"""{task} Use only these numbers. Present causes as possibilities.
{json.dumps(facts)}"""

    async def events():
        text = ""
        async for event in gemini_service.stream(prompt):
            data = json.loads(event[6:])
            text += data.get("text", "")
            if data.get("done") and kind == "memo":
                async with Session() as session:
                    (await session.get(Review, review_id)).memo = text
                    await session.commit()
            yield event

    return StreamingResponse(events(), media_type="text/event-stream")