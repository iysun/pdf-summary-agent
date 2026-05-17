import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.database import Base

if TYPE_CHECKING:
    from app.schemas import AgentExtractionResult, DocumentListItem, DocumentResponse, KeyInfo


class DocumentStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_info: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, native_enum=False, length=32),
        default=DocumentStatus.pending,
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def mark_processing(self) -> None:
        self.status = DocumentStatus.processing
        self.touch()

    def apply_extraction(self, extraction: "AgentExtractionResult") -> None:
        self.summary = extraction.summary
        self.key_info = extraction.key_info.model_dump()
        self.status = DocumentStatus.completed
        self.error_message = None
        self.touch()

    def mark_failed(self, message: str) -> None:
        self.status = DocumentStatus.failed
        self.error_message = message
        self.touch()

    def touch(self) -> None:
        self.updated_at = datetime.now(UTC)

    def parsed_key_info(self) -> "KeyInfo | None":
        from app.schemas import KeyInfo

        if not self.key_info:
            return None
        return KeyInfo.model_validate(self.key_info)

    def to_response(self) -> "DocumentResponse":
        from app.schemas import DocumentResponse

        return DocumentResponse(
            id=self.id,
            filename=self.filename,
            status=self.status.value,
            summary=self.summary,
            key_info=self.parsed_key_info(),
            error_message=self.error_message,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    def to_list_item(self) -> "DocumentListItem":
        from app.schemas import DocumentListItem

        preview = self.summary
        if preview and len(preview) > 120:
            preview = preview[:120] + "…"

        return DocumentListItem(
            id=self.id,
            filename=self.filename,
            status=self.status.value,
            summary_preview=preview,
            created_at=self.created_at,
        )
