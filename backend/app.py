import warnings
warnings.filterwarnings("ignore", message="resource_tracker: There appear to be.*")

import os
import tempfile
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from config import config
from rag_engine import RAGEngine

app = FastAPI(title="My NotebookLM")
rag_engine = RAGEngine(config)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# --- Pydantic models ---

class UploadResponse(BaseModel):
    success: bool
    doc_name: str
    chunk_count: int
    summary: str


class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    session_id: str


class StatusResponse(BaseModel):
    has_document: bool
    doc_name: Optional[str]
    chunk_count: int
    summary: Optional[str]


class InfographicResponse(BaseModel):
    title: str
    document_type: str
    main_topic: str
    key_themes: List[Dict[str, Any]]
    key_facts: List[str]
    takeaway: str


# --- Endpoints ---

@app.post("/api/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or "document"
    ext = os.path.splitext(filename)[1].lower()

    if ext not in config.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(config.ALLOWED_EXTENSIONS)}",
        )

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > config.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {config.MAX_FILE_SIZE_MB}MB.",
        )

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(contents)
            tmp_path = tmp.name

        summary, chunk_count = rag_engine.ingest_document(tmp_path, filename)

        return UploadResponse(
            success=True,
            doc_name=filename,
            chunk_count=chunk_count,
            summary=summary,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        answer, sources, session_id = rag_engine.chat(request.query, request.session_id)
        return ChatResponse(answer=answer, sources=sources, session_id=session_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/status", response_model=StatusResponse)
async def get_status():
    status = rag_engine.get_status()
    return StatusResponse(**status)


@app.get("/api/infographic", response_model=InfographicResponse)
async def get_infographic():
    try:
        data = rag_engine.get_infographic()
        return InfographicResponse(**data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate infographic: {str(e)}")


# --- Static frontend ---
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")
