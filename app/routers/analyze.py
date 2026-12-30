import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models import Anomaly, Statement
from app.services import gemini_service
from app.services.anomaly_service import find_anomalies
from app.utils.period import prev_period

router = APIRouter()


@router.post("/analyze/{period}")
async def analyze(period: str, db: AsyncSession = Depends(get_db)):
    try:
        previous = prev_period(period)
    except ValueError as error:
        raise HTTPException(400, str(error))

    rows = await db.scalars(
        select(Statement).where(Statement.period.in_([period, previous])))
    data = {r.period: {i["name"]: i["value"] for i in r.line_items} for r in rows}
    if period not in data or previous not in data:
        raise HTTPException(404, f"Upload both {previous} and {period} first")

    found = find_anomalies(period, data[period], data[previous])
    await db.execute(delete(Anomaly).where(Anomaly.period == period))
    db.add_all([Anomaly(**item) for item in found])
    await db.commit()

    prompt = f"""You are a careful auditor. Explain each flagged change from
{previous} to {period} in plain English. Use only these numbers, keep the risk
level, and give causes as possibilities to check. If empty, say nothing crossed
the threshold.
{json.dumps(found)}"""
    return StreamingResponse(
        gemini_service.stream(prompt), media_type="text/event-stream")
