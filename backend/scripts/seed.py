import asyncio

from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import AsyncSessionLocal, engine
import app.models  # noqa: F401


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_database(db)
    print("RESQFLOW database seeded successfully.")


if __name__ == "__main__":
    asyncio.run(main())
