# SmartDocs Platform 📚

An intelligent Document RAG (Retrieval-Augmented Generation) REST API and UI built with **FastAPI**, **LangChain**, and **Streamlit**.

This platform allows you to upload documents (PDF, DOCX, TXT), parse them into embeddings using local HuggingFace models, store them in a vector database (`pgvector`), and ask questions about the documents using AI models.

## 📂 Project Structure

```
smartdocs/phase1-rest-api/
├── main.py               ← App entrypoint (FastAPI)
├── docker-compose.yml    ← Local development environment (App + pgvector DB)
├── requirements.txt      ← Python dependencies
├── app/
│   ├── config/           ← Environment and LLM configurations
│   ├── control/agents/   ← Agent logic (Parsing, Chunking, Q&A RAG)
│   ├── core/             ← Database setup, LLM Client, Prompt Loaders 
│   ├── models/           ← SQLAlchemy database models (Document, Chunk)
│   ├── routes/           ← FastAPI route handlers (`/documents`)
│   └── schemas/          ← Pydantic schemas for data validation
└── streamlit_app/
    └── app.py            ← Interactive UI
```

## 🚀 Quick Start (Docker)

The easiest way to run the entire stack (FastAPI Backend + PostgreSQL Vector DB + Streamlit Frontend) is using Docker Compose.

```bash
# 1. Build and start the containers in detached mode
docker compose up --build -d

# 2. Access the services:
#    → Frontend UI:      http://localhost:8501 
#    → Backend API Docs: http://localhost:8000/docs
```

## 🚀 Native Development Setup

If you prefer to run the applications natively for development or debugging:

```bash
# 1. Start ONLY the database via Docker
docker compose up db -d

# 2. Setup your virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
pip install streamlit pandas requests  # For the frontend

# 4. Run the FastAPI Backend
uvicorn main:app --reload
# (Runs on http://localhost:8000)

# 5. In a new terminal, run the Streamlit Frontend
source venv/bin/activate
streamlit run streamlit_app/app.py
# (Runs on http://localhost:8501)
```

## 📡 Key API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| `GET` | `/health` | System health check |
| `GET` | `/documents/` | List all uploaded documents |
| `POST` | `/documents/upload` | Upload and parse a new document (`.pdf`, `.docx`, `.txt`) |
| `POST` | `/documents/ask` | Ask a question about a specific document using RAG |
| `DELETE` | `/documents/{id}` | Delete a document and its vector chunks |

## 🧠 LLM Support
The platform is designed to be provider-agnostic. Check `app/config/default_config.yaml` to specify which LLM provider to use for answering questions (`provider: "openai" | "gemini" | "groq" | "ollama"`).

Ensure you have the appropriate API keys configured in a local `.env` file if using a cloud provider (e.g., `OPENAI_API_KEY`, `GROQ_API_KEY`). Local models via `ollama` require no API key. Embeddings are generated locally using HuggingFace's `all-MiniLM-L6-v2`.
