"""app/control/agents/qa_agent.py
===================================
RAG-style Q&A agent — retrieves relevant chunks, builds context, calls LLM.

Responsibility: Document model + question → answer string

Mirrors dams-ingestion-dev:
  src/control/agents/data_extraction_agent.py (LLM + retrieval piece)

Phase 3+: retrieve_chunks() becomes a VectorDB similarity search.
"""

from langchain_core.language_models import BaseLanguageModel

from app.core.prompt_loader import load_prompt
from app.models.document import Chunk, Document


from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class QAAgent:
    """Answers questions about a document using RAG.

    Usage (called by documents route):
        agent = QAAgent(llm, session)
        answer = agent.answer(doc, question, top_k=3)
    """

    def __init__(self, llm: BaseLanguageModel, session: AsyncSession):
        self.llm    = llm
        self.session = session
        self.prompt = load_prompt("qa_prompt")   # loads prompts/qa_prompt.poml
        self.chain  = self.prompt | self.llm

    async def retrieve_chunks(self, doc_id: str, query: str, top_k: int) -> list[Chunk]:
        """Convert query to vector and run pgvector cosine similarity search."""
        from app.core.llm_client import get_embeddings
        embed_model = get_embeddings()
        query_embedding = embed_model.embed_query(query)

        stmt = (
            select(Chunk)
            .where(Chunk.document_id == doc_id)
            .order_by(Chunk.embedding.cosine_distance(query_embedding))
            .limit(top_k)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def answer(self, doc: Document, question: str, top_k: int = 3) -> tuple[str, int]:
        """Run the RAG pipeline.

        Returns:
            (answer_text, chunks_used_count)
        """
        chunks  = await self.retrieve_chunks(doc.document_id, question, top_k)
        
        if not chunks:
            return "I couldn't find any context for this document in the database.", 0
            
        context = "\n\n---\n\n".join(
            f"[Chunk {c.chunk_index + 1}]\n{c.text}" for c in chunks
        )
        response    = self.chain.invoke({"context": context, "question": question})
        answer_text = response.content if hasattr(response, "content") else str(response)
        return answer_text.strip(), len(chunks)
