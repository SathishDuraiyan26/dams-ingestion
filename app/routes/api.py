"""app/routes/api.py
=====================
Central router — registers all route modules with their prefixes and tags.

Pattern:
  main.py imports ONE api_router from here.
  Adding a new feature = add one line here.

Mirrors how DAMS registers servicers in app.py.
"""

from fastapi import APIRouter

from app.routes import documents

api_router = APIRouter()

api_router.include_router(documents.router, prefix="/documents", tags=["📄 Documents"])
