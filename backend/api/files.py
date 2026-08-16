"""File download, export, and multipart document upload endpoints."""
import os
import shutil
import logging
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse

from backend.config import get_settings
from backend.services.document_service import get_document_service
from backend.knowledge import get_knowledge_service

router = APIRouter()
logger = logging.getLogger("pkos.api.files")


@router.get("/files/download/{filename}")
def download_generated_file(filename: str):
    """Download a generated Word document, PDF, Excel sheet, or presentation."""
    settings = get_settings()
    file_path = Path(settings.data_dir) / "generated" / filename
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found or expired.")
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/octet-stream"
    )


@router.post("/knowledge/upload")
async def upload_and_ingest_file(file: UploadFile = File(...)):
    """Upload a PDF, Word, PowerPoint, Excel, CSV, or Text file, extract text, and index into knowledge base."""
    settings = get_settings()
    doc_svc = get_document_service()
    know_svc = get_knowledge_service()

    upload_dir = Path(settings.data_dir) / "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    clean_filename = os.path.basename(file.filename or "uploaded_file.txt")
    dest_path = upload_dir / clean_filename

    # Save uploaded file
    try:
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # Extract text based on extension
    ext = os.path.splitext(clean_filename)[1].lower()
    extracted_text = ""

    try:
        if ext == ".pdf":
            extracted_text = doc_svc.extract_pdf_text(str(dest_path))
        elif ext in (".docx", ".doc"):
            extracted_text = doc_svc.read_word_document(str(dest_path))
        elif ext in (".pptx", ".ppt"):
            extracted_text = doc_svc.read_presentation(str(dest_path))
        elif ext in (".xlsx", ".csv"):
            data = doc_svc.read_spreadsheet(str(dest_path))
            header_line = " | ".join(data.get("headers", []))
            row_lines = [" | ".join([str(c) for c in r]) for r in data.get("rows", [])[:200]]
            extracted_text = f"Spreadsheet: {clean_filename}\n{header_line}\n" + "\n".join(row_lines)
        else:
            # Plaintext / markdown
            with open(dest_path, "r", encoding="utf-8", errors="replace") as f:
                extracted_text = f.read()
    except Exception as e:
        logger.error(f"Error parsing uploaded file {clean_filename}: {e}")
        raise HTTPException(status_code=400, detail=f"Error parsing file content: {e}")

    if not extracted_text.strip():
        raise HTTPException(status_code=400, detail="No readable text could be extracted from the file.")

    # Ingest extracted text into pgvector vector store & knowledge graph
    chunk_ids = know_svc.ingest_text(
        title=clean_filename,
        content=extracted_text,
        source="file_upload",
        metadata={"filename": clean_filename, "size_bytes": os.path.getsize(dest_path)}
    )

    return {
        "status": "success",
        "filename": clean_filename,
        "chunks_indexed": len(chunk_ids),
        "chunk_ids": chunk_ids,
        "characters_extracted": len(extracted_text)
    }
