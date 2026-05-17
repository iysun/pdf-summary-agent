import uuid
from pathlib import Path

from app.agent import PdfSummaryAgent
from app.config import settings
from app.models import Document
from app.pdf_extractor import extract_text_from_path
from app.repositories import DocumentRepository
from app.schemas import DocumentListItem, DocumentResponse


def _ensure_upload_dir() -> Path:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


async def create_document_from_upload(
    repo: DocumentRepository,
    filename: str,
    file_bytes: bytes,
) -> Document:
    upload_dir = _ensure_upload_dir()
    safe_name = f"{uuid.uuid4().hex}_{Path(filename).name}"
    file_path = upload_dir / safe_name
    file_path.write_bytes(file_bytes)

    return await repo.create_pending(filename=filename, file_path=str(file_path))


async def process_document(repo: DocumentRepository, document_id: int) -> Document:
    document = await repo.get_or_raise(document_id)

    try:
        document.raw_text = extract_text_from_path(Path(document.file_path))
        extraction = PdfSummaryAgent().analyze(document.raw_text)
        document.apply_extraction(extraction)
    except Exception as exc:  # noqa: BLE001
        document.mark_failed(str(exc))

    return await repo.save(document)


async def get_document(
    repo: DocumentRepository, document_id: int
) -> Document | None:
    return await repo.get_by_id(document_id)


async def list_documents(
    repo: DocumentRepository, skip: int = 0, limit: int = 20
) -> tuple[list[DocumentListItem], int]:
    documents = await repo.list_recent(skip=skip, limit=limit)
    total = await repo.count()
    return [doc.to_list_item() for doc in documents], total


def document_to_response(document: Document) -> DocumentResponse:
    return document.to_response()
