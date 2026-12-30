from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.models import Statement
from app.schemas import Extraction
from app.services import gemini_service
from app.services.parser_service import read_text

router = APIRouter()


@router.post("/upload", response_model=Extraction)
async def upload(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    text = read_text(file.filename, await file.read())
    if not text:
        raise HTTPException(400, "No readable text (scanned PDFs need OCR)")
    try:
        data = Extraction.model_validate(
            await gemini_service.extract(text, file.filename))
    except ValueError:
        raise HTTPException(422, "Could not extract clean data from this file")

    # same period uploaded again replaces the old copy
    await db.execute(delete(Statement).where(Statement.period == data.period))
    db.add(Statement(filename=file.filename, **data.model_dump()))
    await db.commit()
    return data
