"""LangChain tools for Word, PDF, PowerPoint, Excel, and Skill Creator capabilities."""
import json
import logging
from typing import Optional
from langchain_core.tools import tool

from backend.services.document_service import get_document_service
from backend.db import get_db, SkillModel

logger = logging.getLogger("pkos.tools.documents")


@tool
def generate_word_document(title: str, content: str, filename: Optional[str] = None) -> str:
    """Create a polished Microsoft Word document (.docx) with formatted headings, paragraphs, and bullet points.
    Use this tool whenever the user asks to generate a Word doc, document, or .docx file."""
    svc = get_document_service()
    res = svc.create_word_document(title=title, content=content, filename=filename)
    return f"Word document successfully created!\n- Filename: {res['filename']}\n- Download URL: {res['download_url']}\n- Path: {res['file_path']}"


@tool
def generate_pdf_document(title: str, content: str, filename: Optional[str] = None) -> str:
    """Create a publication-ready PDF document with styled typography and headers.
    Use this tool whenever the user asks to create a PDF or export a report as PDF."""
    svc = get_document_service()
    res = svc.create_pdf(title=title, content=content, filename=filename)
    return f"PDF document successfully created!\n- Filename: {res['filename']}\n- Download URL: {res['download_url']}\n- Path: {res['file_path']}"


@tool
def generate_powerpoint_presentation(
    title: str,
    subtitle: str = "",
    slides_json: str = "[]",
    filename: Optional[str] = None
) -> str:
    """Create a Microsoft PowerPoint presentation (.pptx) with structured slides and bullet points.
    'slides_json' should be a JSON array of objects: [{"title": "Slide 1", "points": ["Point A", "Point B"]}]"""
    svc = get_document_service()
    try:
        parsed_slides = json.loads(slides_json) if isinstance(slides_json, str) else slides_json
    except Exception:
        parsed_slides = []
    res = svc.create_presentation(title=title, subtitle=subtitle, slides=parsed_slides, filename=filename)
    return f"PowerPoint presentation successfully created!\n- Filename: {res['filename']}\n- Total Slides: {res['slides_count']}\n- Download URL: {res['download_url']}"


@tool
def generate_excel_spreadsheet(
    sheet_name: str,
    headers_json: str,
    rows_json: str,
    filename: Optional[str] = None
) -> str:
    """Create a Microsoft Excel spreadsheet (.xlsx) with styled dark headers and structured data rows.
    'headers_json' is a JSON list of column names, and 'rows_json' is a JSON list of row lists."""
    svc = get_document_service()
    try:
        headers = json.loads(headers_json) if isinstance(headers_json, str) else headers_json
        rows = json.loads(rows_json) if isinstance(rows_json, str) else rows_json
    except Exception as e:
        return f"Error parsing spreadsheet parameters: {e}"
    res = svc.create_spreadsheet(sheet_name=sheet_name, headers=headers, rows=rows, filename=filename)
    return f"Excel spreadsheet successfully created!\n- Filename: {res['filename']}\n- Rows: {res['rows_count']}\n- Download URL: {res['download_url']}"


@tool
def create_new_agent_skill(
    skill_name: str,
    skill_description: str,
    skill_system_instructions: str
) -> str:
    """Create and register a new persistent skill capability into the PKOS database.
    Use this tool when the user asks to build or teach the AI a new custom skill."""
    db = get_db()
    skill = SkillModel(
        name=skill_name,
        description=skill_description,
        prompt=skill_system_instructions,
        author="Skill Creator (AI)",
        category="Personal",
        enabled=True
    )
    saved = db.save_skill(skill)
    return f"Skill '{saved.name}' (ID: {saved.id}) successfully created and enabled for all future sessions."


def get_document_tools() -> list:
    """Return all document manipulation tools."""
    return [
        generate_word_document,
        generate_pdf_document,
        generate_powerpoint_presentation,
        generate_excel_spreadsheet,
        create_new_agent_skill
    ]
