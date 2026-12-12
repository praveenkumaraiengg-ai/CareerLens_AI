from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .services import CareerLensService

app = FastAPI(title="CareerLens AI", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = Path("data")
service = CareerLensService(DATA_DIR)


class ChatRequest(BaseModel):
    question: str


@app.get("/api/health")
def health():
    return {"status": "ok", "message": "CareerLens API is running"}


@app.get("/api/documents")
def list_documents():
    return {"documents": service.list_documents()}


@app.post("/api/upload")
async def upload_document(
    doc_type: Literal["resume", "job"],
    file: UploadFile = File(...)
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(400, "Please upload a PDF, DOCX, or TXT file.")

    content = await file.read()
    if not content:
        raise HTTPException(400, "The uploaded file is empty.")

    try:
        result = service.add_document(file.filename or "uploaded-file", suffix, content, doc_type)
        return result
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(500, "Could not process the document.") from exc


@app.post("/api/chat")
def chat(request: ChatRequest):
    if not request.question.strip():
        raise HTTPException(400, "Enter a question first.")
    try:
        return service.answer_question(request.question)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.post("/api/analyze")
def analyze():
    try:
        return service.analyze_match()
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
