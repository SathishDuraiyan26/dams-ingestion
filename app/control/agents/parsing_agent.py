"""app/control/agents/parsing_agent.py
========================================
Parses uploaded files into a flat list of text chunks.

Responsibility: file bytes + MIME type → list[str] (chunks)

Mirrors dams-ingestion-dev:
  src/control/agents/parsing_agent.py  +  chunking_agent.py
"""

import os
import tempfile
from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader

from app.core.llm_client import get_text_splitter

# MIME → LangChain loader
_LOADER_MAP = {
    "application/pdf":     PyPDFLoader,
    "text/plain":          TextLoader,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": Docx2txtLoader,
}


class ParsingAgent:
    """Loads and chunks documents.

    Usage (called by documents route):
        agent = ParsingAgent()
        chunks = await agent.parse(file_bytes, mime_type, filename)
    """

    async def parse(
        self,
        file_bytes: bytes,
        mime_type: str,
        filename: str,
    ) -> tuple[list[str], int]:
        """Parse file bytes into text chunks.

        Returns:
            (chunks, total_characters)
        """
        suffix  = Path(filename).suffix or ".tmp"
        loader_cls = _LOADER_MAP.get(mime_type, TextLoader)

        # Write to temp file (LangChain loaders need a path)
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        try:
            loader   = loader_cls(tmp_path)
            lc_docs  = loader.load()
            full_text = "\n\n".join(d.page_content for d in lc_docs)
        finally:
            os.unlink(tmp_path)

        if not full_text.strip():
            raise ValueError("No text could be extracted from the uploaded file.")

        splitter = get_text_splitter()
        chunks   = splitter.split_text(full_text)
        
        # Generate vector embeddings for all chunks via HuggingFace
        from app.core.llm_client import get_embeddings
        embed_model = get_embeddings()
        embeddings  = embed_model.embed_documents(chunks)
        
        return chunks, embeddings, len(full_text)


# Module-level singleton
parsing_agent = ParsingAgent()
