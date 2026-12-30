import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models import Anomaly
from app.services import gemini_service

router = APIRouter()


@router.post("/memo/{period}")
async def memo(period: str, db: AsyncSession = Depends(get_db)):
    rows = await db.scalars(select(Anomaly).where(Anomaly.period == period))
    found = [{"item": a.item, "change_pct": a.change_pct, "from": a.from_value,
              "to": a.to_value, "risk": a.risk} for a in rows]
    if not found:
        raise HTTPException(404, "No anomalies saved. Run analyze first")

    prompt = f"""Write a draft audit memo in markdown for {period} with sections:
Executive Summary, Findings, Risk Assessment, Recommended Actions.
Use only these numbers and do not state unverified causes as fact.
{json.dumps(found)}"""
    return StreamingResponse(
        gemini_service.stream(prompt, memo_period=period),
        media_type="text/event-stream")
