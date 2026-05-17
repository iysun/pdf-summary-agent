from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
from app.repositories import DocumentRepository
from app.repositories.deps import get_document_repository
from app.schemas import DocumentCreateResponse, DocumentListResponse, DocumentResponse
from app.services import (
    create_document_from_upload,
    get_document,
    list_documents,
    process_document,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="PDF Summary Agent",
    description="从 PDF 提取关键信息并生成摘要的 Agent API",
    version="0.1.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def serve_frontend() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/v1/documents", response_model=DocumentCreateResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentCreateResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持 PDF 文件")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="文件为空")

    doc = await create_document_from_upload(repo, file.filename, content)
    background_tasks.add_task(_process_in_background, doc.id)

    return DocumentCreateResponse(
        id=doc.id,
        filename=doc.filename,
        status=doc.status.value,
        message="已接收，正在后台分析",
    )


async def _process_in_background(document_id: int) -> None:
    from app.database import async_session
    from app.repositories import DocumentRepository

    async with async_session() as session:
        repo = DocumentRepository(session)
        await process_document(repo, document_id)


@app.post("/api/v1/documents/{document_id}/analyze", response_model=DocumentResponse)
async def analyze_sync(
    document_id: int,
    repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentResponse:
    doc = await get_document(repo, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    doc = await process_document(repo, document_id)
    return doc.to_response()


@app.get("/api/v1/documents/{document_id}", response_model=DocumentResponse)
async def get_document_detail(
    document_id: int,
    repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentResponse:
    doc = await get_document(repo, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc.to_response()


@app.get("/api/v1/documents", response_model=DocumentListResponse)
async def get_documents(
    skip: int = 0,
    limit: int = 20,
    repo: DocumentRepository = Depends(get_document_repository),
) -> DocumentListResponse:
    if limit > 100:
        limit = 100
    items, total = await list_documents(repo, skip=skip, limit=limit)
    return DocumentListResponse(items=items, total=total)


def run() -> None:
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
