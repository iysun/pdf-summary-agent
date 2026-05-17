from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.repositories.document_repository import DocumentRepository


async def get_document_repository(
    db: AsyncSession = Depends(get_db),
) -> AsyncGenerator[DocumentRepository, None]:
    yield DocumentRepository(db)
