import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from app.models.base import Base

def utcnow():
    return datetime.now(timezone.utc)

class Document(Base):
    __tablename__ = "documents"
    __pk__ = "document_id"  # For generic BaseRepository

    document_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    total_chunks = Column(Integer, default=0)
    total_characters = Column(Integer, default=0)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow)

    # 1-to-many relationship with chunks
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan", lazy="selectin")


class Chunk(Base):
    __tablename__ = "chunks"
    __pk__ = "chunk_id"

    chunk_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String(36), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    text = Column(String, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    
    # We will use 384 as the standard dimension for HuggingFace all-MiniLM-L6-v2 embeddings. 
    embedding = Column(Vector(384))

    document = relationship("Document", back_populates="chunks")
