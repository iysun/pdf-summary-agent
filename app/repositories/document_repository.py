from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentStatus
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Document)

    async def create_pending(
        self,
        *,
        filename: str,
        file_path: str,
    ) -> Document:
        document = Document(
            filename=filename,
            file_path=file_path,
            status=DocumentStatus.processing,
        )
        return await self.add(document)

    async def list_recent(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Document]:
        result = await self.session.execute(
            select(Document)
            .order_by(Document.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_or_raise(self, document_id: int) -> Document:
        document = await self.get_by_id(document_id)
        if document is None:
            raise LookupError(f"文档不存在: {document_id}")
        return document
