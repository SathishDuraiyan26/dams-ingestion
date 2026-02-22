"""app/schemas/document_schemas.py
====================================
Pydantic schemas for the Documents API (Phase 2).

Endpoints:
  POST /documents/upload  → UploadResponseSchema
  POST /documents/ask     → AskRequestSchema → AskResponseSchema
  GET  /documents/        → DocumentListResponseSchema
"""

from datetime import datetime
from pydantic import BaseModel, Field


# ─────────────────────────────────────────────────────────────────────────────
# Upload
# ─────────────────────────────────────────────────────────────────────────────

class UploadResponseSchema(BaseModel):
    """Response after a successful document upload."""
    document_id: str = Field(description="Unique ID for this uploaded document")
    filename: str
    file_type: str
    total_chunks: int = Field(description="Number of text chunks extracted")
    total_characters: int = Field(description="Total characters in the document")
    uploaded_at: datetime


# ─────────────────────────────────────────────────────────────────────────────
# Ask (Q&A)
# ─────────────────────────────────────────────────────────────────────────────

class AskRequestSchema(BaseModel):
    """Request body for asking a question about a document."""
    document_id: str = Field(description="The document_id returned from /upload")
    question: str = Field(
        ...,
        min_length=3,
        description="Your question about the document",
        examples=["What is the total contract amount?"],
    )


class AskResponseSchema(BaseModel):
    """Response from the LLM after answering a question."""
    document_id: str
    question: str
    answer: str = Field(description="LLM-generated answer based on document content")
    chunks_used: int = Field(description="Number of chunks sent to LLM as context")
    llm_provider: str = Field(description="Which LLM was used (openai / ollama)")
    llm_model: str


# ─────────────────────────────────────────────────────────────────────────────
# Document listing
# ─────────────────────────────────────────────────────────────────────────────

class DocumentInfoSchema(BaseModel):
    """Summary info for a single uploaded document."""
    document_id: str
    filename: str
    file_type: str
    total_chunks: int
    total_characters: int
    uploaded_at: datetime


class DocumentListResponseSchema(BaseModel):
    """Response for listing all uploaded documents."""
    total: int
    documents: list[DocumentInfoSchema]
