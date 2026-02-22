"""app/routes/documents.py — Document route handlers (Phase 2)
==============================================================
Routes → Agents (parsing, qa) → Repository
"""

import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from langchain_core.language_models import BaseLanguageModel

from app.config.config_manager import config_manager
from app.control.agents.parsing_agent import parsing_agent
from app.control.agents.qa_agent import QAAgent
from app.dependencies.dependency import get_document_repo, get_llm
from app.models.document import Chunk, Document
from app.repositories.repository import BaseRepository
from app.schemas.document_schemas import (
    AskRequestSchema,
    AskResponseSchema,
    DocumentInfoSchema,
    DocumentListResponseSchema,
    UploadResponseSchema,
)

router = APIRouter()

_ALLOWED_TYPES = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
]


def _to_info(doc: Document) -> DocumentInfoSchema:
    return DocumentInfoSchema(
        document_id=doc.document_id,
        filename=doc.filename,
        file_type=doc.file_type,
        total_chunks=doc.total_chunks,
        total_characters=doc.total_characters,
        uploaded_at=doc.uploaded_at,
    )


# GET /documents/
@router.get("/", response_model=DocumentListResponseSchema, summary="List uploaded documents")
async def list_documents(repo: BaseRepository = Depends(get_document_repo)):
    docs = await repo.get_all(sort_by="uploaded_at", reverse=True)
    return DocumentListResponseSchema(total=len(docs), documents=[_to_info(d) for d in docs])


# POST /documents/upload
@router.post(
    "/upload",
    response_model=UploadResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a PDF/DOCX/TXT document",
)
async def upload_document(
    file: UploadFile = File(...),
    repo: BaseRepository = Depends(get_document_repo),
):
    # 1. Validate MIME type
    mime = (file.content_type or "").split(";")[0].strip()
    if file.filename and file.filename.endswith(".txt"):
        mime = "text/plain"
    if mime not in _ALLOWED_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            detail=f"Unsupported type '{mime}'. Allowed: {_ALLOWED_TYPES}")

    # 2. Read file bytes
    file_bytes = await file.read()

    # 3. Parsing agent → chunks + embeddings
    try:
        chunks, embeddings, total_chars = await parsing_agent.parse(file_bytes, mime, file.filename or "doc")
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    # 4. Build Document model + Chunk models
    doc_id = str(uuid.uuid4())
    chunk_records = [
        Chunk(chunk_id=str(uuid.uuid4()), document_id=doc_id, text=c, chunk_index=i, embedding=embeddings[i])
        for i, c in enumerate(chunks)
    ]
    doc = Document(
        document_id=doc_id,
        filename=file.filename or "unnamed",
        file_type=mime,
        total_chunks=len(chunks),
        total_characters=total_chars,
        chunks=chunk_records,
    )

    # 5. Save via generic repository
    await repo.save(doc)

    return UploadResponseSchema(
        document_id=doc.document_id,
        filename=doc.filename,
        file_type=doc.file_type,
        total_chunks=doc.total_chunks,
        total_characters=doc.total_characters,
        uploaded_at=doc.uploaded_at,
    )


# POST /documents/ask
@router.post("/ask", response_model=AskResponseSchema, summary="Ask a question about a document")
async def ask_document(
    payload: AskRequestSchema,
    repo: BaseRepository = Depends(get_document_repo),
    llm: BaseLanguageModel = Depends(get_llm),
):
    # 1. Fetch document
    doc = await repo.get_by_id(payload.document_id)
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            detail=f"Document '{payload.document_id}' not found. Upload first.")

    # 2. QA agent runs retrieval + LLM
    top_k = int(config_manager.get("chunking.top_k_chunks", 3))
    agent = QAAgent(llm, repo._session)
    try:
        answer, chunks_used = await agent.answer(doc, payload.question, top_k=top_k)
    except RuntimeError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))

    # 3. Return response
    llm_cfg  = config_manager.get_config().get("llm", {})
    provider = llm_cfg.get("provider", "openai")

    if provider == "ollama":
        model = llm_cfg.get("ollama_model", "unknown")
    elif provider == "groq":
        model = llm_cfg.get("groq_model", "unknown")
    elif provider == "gemini":
        model = llm_cfg.get("gemini_model", "unknown")
    else:
        model = llm_cfg.get("model", "unknown")

    return AskResponseSchema(
        document_id=payload.document_id,
        question=payload.question,
        answer=answer,
        chunks_used=chunks_used,
        llm_provider=provider,
        llm_model=model,
    )
