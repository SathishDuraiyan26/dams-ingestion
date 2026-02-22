"""app/core/llm_client.py
=========================
LangChain LLM + Document Loading abstraction.

Supports two providers (set in default_config.yaml → llm.provider):
  "openai"  → OpenAI GPT (requires OPENAI_API_KEY in .env)
  "ollama"  → Local free LLMs via Ollama (no key needed!)

Mirrors dams-ingestion-dev pattern:
  src/control/llm/  →  app/core/llm_client.py

LEARN: Why abstract the LLM like this?
  - You can swap OpenAI → Ollama → Gemini without changing routes
  - Same pattern used in DAMS for multi-provider LLM support
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings

from app.config.config_manager import config_manager

# Load .env file if it exists (for OPENAI_API_KEY / GOOGLE_API_KEY etc.)
load_dotenv()


# ─────────────────────────────────────────────────────────────────────────────
# LLM Factory — picks the right provider from config
# ─────────────────────────────────────────────────────────────────────────────

def get_llm() -> BaseLanguageModel:
    """Return a LangChain LLM instance based on config.

    Config key: llm.provider  →  "openai" | "gemini" | "groq" | "ollama"

    Usage:
        from app.core.llm_client import get_llm
        llm = get_llm()
        response = llm.invoke("Hello!")
    """
    llm_cfg = config_manager.get_config().get("llm", {})
    provider = llm_cfg.get("provider", "openai")
    temperature = float(llm_cfg.get("temperature", 0.0))
    max_tokens = int(llm_cfg.get("max_tokens", 1024))

    if provider == "ollama":
        # FREE — local LLMs, no API key needed
        # Install: https://ollama.ai → run: ollama pull llama3.2
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=llm_cfg.get("ollama_model", "llama3.2"),
            base_url=llm_cfg.get("ollama_base_url", "http://localhost:11434"),
            temperature=temperature,
        )

    elif provider == "gemini":
        # Google Gemini — needs GOOGLE_API_KEY in .env
        # (also accepts OPENAI_API_KEY for backwards compat)
        from langchain_google_genai import ChatGoogleGenerativeAI
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GOOGLE_API_KEY not set.\n"
                "Add it to .env file: GOOGLE_API_KEY=AIzaSy..."
            )
        return ChatGoogleGenerativeAI(
            model=llm_cfg.get("gemini_model", "gemini-2.0-flash"),
            temperature=temperature,
            google_api_key=api_key,
        )

    elif provider == "groq":
        # Groq (Fast Inference) — needs GROQ_API_KEY in .env
        from langchain_groq import ChatGroq
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY not set.\n"
                "Add it to .env file: GROQ_API_KEY=gsk_..."
            )
        return ChatGroq(
            model=llm_cfg.get("groq_model", "llama-3.3-70b-versatile"),
            temperature=temperature,
            groq_api_key=api_key,
        )

    else:
        # OpenAI (default) — needs OPENAI_API_KEY in .env
        from langchain_openai import ChatOpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY not set.\n"
                "Either: (1) add it to .env file, or\n"
                "        (2) set llm.provider=gemini for Google, or\n"
                "        (3) set llm.provider=ollama for free local LLMs"
            )
        return ChatOpenAI(
            model=llm_cfg.get("model", "gpt-4o-mini"),
            temperature=temperature,
            max_tokens=max_tokens,
            api_key=api_key,
        )


# ─────────────────────────────────────────────────────────────────────────────
# Embeddings Factory
# ─────────────────────────────────────────────────────────────────────────────

def get_embeddings() -> HuggingFaceEmbeddings:
    """Return a LangChain Embeddings instance.
    
    Using HuggingFace 'all-MiniLM-L6-v2' (384 dimensions) for local/free embeddings.
    """
    embeddings_cfg = config_manager.get_config().get("embeddings", {})
    
    model_name = embeddings_cfg.get("model_name", "all-MiniLM-L6-v2")
    model_kwargs = embeddings_cfg.get("model_kwargs", {"device": "cpu"})
    encode_kwargs = embeddings_cfg.get("encode_kwargs", {})
    
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Text Splitter — splits long documents into chunks
# ─────────────────────────────────────────────────────────────────────────────

def get_text_splitter() -> RecursiveCharacterTextSplitter:
    """Return a configured LangChain text splitter.

    LEARN: Why split text into chunks?
      LLMs have a "context window" limit (e.g. 128k tokens for GPT-4o).
      For very large documents, you can't send the whole thing.
      Chunking lets you send only the RELEVANT parts → better & cheaper.

      chunk_size    = max characters per chunk
      chunk_overlap = how much the next chunk repeats from the previous one
                      (keeps context at boundaries — e.g. a sentence split in two)
    """
    chunking_cfg = config_manager.get_config().get("chunking", {})
    return RecursiveCharacterTextSplitter(
        chunk_size=int(chunking_cfg.get("chunk_size", 500)),
        chunk_overlap=int(chunking_cfg.get("chunk_overlap", 50)),
        separators=["\n\n", "\n", ".", "!", "?", ",", " "],
    )
