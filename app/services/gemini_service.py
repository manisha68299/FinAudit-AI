# Everything that talks to Gemini is in this file
import json
import logging
from functools import lru_cache

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.database import Session
from app.models import AuditMemo


@lru_cache
def client():
    # created on first use, so tests can run without a key
    return genai.Client(api_key=GEMINI_API_KEY)


async def extract(text: str, filename: str) -> dict:
    prompt = f"""Read this financial statement and return only JSON:
{{"period": "YYYY-Qn or YYYY", "line_items": [{{"name": "...", "value": 0}}]}}
Take the period from the content or file name. Use standard item names.
Never invent numbers.

File name: {filename}
Content:
{text}"""
    reply = await client().aio.models.generate_content(
        model=GEMINI_MODEL, contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"))
    return json.loads(reply.text)


def sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"


async def stream(prompt: str, memo_period: str | None = None):
    """Stream the answer. If it is a memo, save it at the end."""
    full = ""
    try:
        reply = await client().aio.models.generate_content_stream(
            model=GEMINI_MODEL, contents=prompt)
        async for chunk in reply:
            if chunk.text:
                full += chunk.text
                yield sse({"text": chunk.text})
        if memo_period:
            async with Session() as db:
                db.add(AuditMemo(period=memo_period, content=full))
                await db.commit()
        yield sse({"done": True, "saved": bool(memo_period)})
    except Exception as error:
        logging.exception("streaming failed")
        yield sse({"error": str(error)})
