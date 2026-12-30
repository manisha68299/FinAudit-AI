from app.database import Session


async def get_db():
    # one database session per request, closed automatically
    async with Session() as db:
        yield db
