"""
Case File Summarizer Route
Handles document upload and case summarization
Supports PDF and DOCX formats
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse
import io
import logging
from typing import Dict, Any
from datetime import datetime

import pdfplumber
from docx import Document

logger = logging.getLogger(__name__)

router = APIRouter(tags=["case-summary"])

# Constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_FORMATS = {"pdf", "docx"}
MAX_PAGES = 50  # Max pages to extract from PDF


def validate_file(filename: str, file_size: int) -> None:
    """
    Validate uploaded file format and size.
    
    Args:
        filename: Name of the uploaded file
        file_size: Size of the file in bytes
        
    Raises:
        HTTPException: If file is invalid
    """
    # Check file size
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds 10MB limit. Size: {file_size / (1024*1024):.2f}MB"
        )
    
    # Check file format
    file_extension = filename.split(".")[-1].lower()
    if file_extension not in ALLOWED_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: {file_extension}. Supported: PDF, DOCX"
        )


def extract_pdf_text(file_content: bytes) -> str:
    """
    Extract text from PDF file.
    
    Args:
        file_content: Binary content of PDF file
        
    Returns:
        Extracted text from PDF
        
    Raises:
        HTTPException: If PDF parsing fails
    """
    try:
        pdf_text = ""
        page_count = 0
        
        with pdfplumber.open(io.BytesIO(file_content)) as pdf:
            page_count = len(pdf.pages)
            
            # Limit pages to avoid processing huge documents
            pages_to_process = min(page_count, MAX_PAGES)
            
            for page_idx in range(pages_to_process):
                page = pdf.pages[page_idx]
                text = page.extract_text()
                if text:
                    pdf_text += text + "\n"
        
        if not pdf_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from PDF. File may be empty or image-based."
            )
        
        logger.info(f"Extracted text from {pages_to_process} pages (total: {page_count})")
        return pdf_text
        
    except Exception as e:
        logger.error(f"PDF extraction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse PDF: {str(e)}"
        )


def extract_docx_text(file_content: bytes) -> str:
    """
    Extract text from DOCX file.
    
    Args:
        file_content: Binary content of DOCX file
        
    Returns:
        Extracted text from DOCX
        
    Raises:
        HTTPException: If DOCX parsing fails
    """
    try:
        doc_text = ""
        doc = Document(io.BytesIO(file_content))
        
        # Extract text from paragraphs
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                doc_text += paragraph.text + "\n"
        
        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row.cells)
                if row_text.strip():
                    doc_text += row_text + "\n"
        
        if not doc_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from DOCX. File may be empty."
            )
        
        logger.info(f"Extracted text from DOCX document")
        return doc_text
        
    except Exception as e:
        logger.error(f"DOCX extraction error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse DOCX: {str(e)}"
        )


def extract_document_text(file_content: bytes, filename: str) -> str:
    """
    Extract text from document based on file type.
    
    Args:
        file_content: Binary content of the file
        filename: Name of the file
        
    Returns:
        Extracted text
    """
    file_extension = filename.split(".")[-1].lower()
    
    if file_extension == "pdf":
        return extract_pdf_text(file_content)
    elif file_extension == "docx":
        return extract_docx_text(file_content)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format: {file_extension}"
        )


def summarize_case(text: str) -> Dict[str, Any]:
    """
    Generate a simplified summary of a legal case.
    Uses text analysis to extract key information.
    
    Args:
        text: Full text extracted from document
        
    Returns:
        Dictionary with case summary components
    """
    try:
        # Limit text to first 5000 characters for quicker processing
        text = text[:5000] if len(text) > 5000 else text
        
        lines = text.split("\n")
        
        # Filter out empty lines
        lines = [line.strip() for line in lines if line.strip()]
        
        # Case Overview: First few meaningful lines
        case_overview = " ".join(lines[:5]) if lines else "No case information found."
        if len(case_overview) > 200:
            case_overview = case_overview[:200] + "..."
        
        # Key Facts: Look for numbered items or key sentences
        key_facts = []
        for line in lines[5:20]:  # Look in next 15 lines
            if any(indicator in line.lower() for indicator in 
                   ["facts", "allegation", "claim", "parties", "plaintiff", "defendant", "appellant"]):
                key_facts.append(line)
        
        if not key_facts:
            # If no specific facts found, use next few lines
            key_facts = lines[5:8] if len(lines) > 5 else []
        
        key_facts = key_facts[:3]  # Limit to top 3 facts
        
        # Possible Legal Issues: Look for keywords
        legal_issues = []
        legal_keywords = [
            "violation", "breach", "liability", "damages", "negligence",
            "fraud", "contract", "dispute", "offense", "guilty", "liable"
        ]
        
        for line in lines:
            if any(keyword in line.lower() for keyword in legal_keywords):
                legal_issues.append(line)
                if len(legal_issues) >= 3:
                    break
        
        # Simple Explanation: Combine findings into plain language
        explanation = "This case involves "
        
        if any("contract" in line.lower() for line in lines):
            explanation += "contractual matters"
        elif any("criminal" in line.lower() or "guilty" in line.lower() for line in lines):
            explanation += "criminal charges"
        elif any("civil" in line.lower() or "damages" in line.lower() for line in lines):
            explanation += "civil disputes and damages"
        elif any("property" in line.lower() for line in lines):
            explanation += "property-related matters"
        elif any("employment" in line.lower() for line in lines):
            explanation += "employment-related issues"
        else:
            explanation += "legal matters between parties"
        
        explanation += ". The case centers around disputes and legal arguments presented by both sides."
        
        return {
            "case_overview": case_overview,
            "key_facts": key_facts,
            "legal_issues": legal_issues,
            "simple_explanation": explanation,
            "document_length": len(text),
            "summarized_at": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Case summarization error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to summarize case: {str(e)}"
        )


@router.post("/case-summary")
async def upload_and_summarize_case(file: UploadFile = File(...)) -> JSONResponse:
    """
    Upload a legal case document and get a simplified summary.
    
    Supported formats: PDF, DOCX
    Maximum file size: 10MB
    
    Args:
        file: Uploaded document file
        
    Returns:
        JSON response with case summary
        
    Example:
        POST /api/v1/case-summary
        
        Response:
        {
            "success": true,
            "filename": "case.pdf",
            "summary": {
                "case_overview": "...",
                "key_facts": [...],
                "legal_issues": [...],
                "simple_explanation": "..."
            },
            "timestamp": "2026-03-05T..."
        }
    """
    try:
        # Read file content
        file_content = await file.read()
        
        # Validate file
        validate_file(file.filename, len(file_content))
        
        logger.info(f"Processing file: {file.filename} (size: {len(file_content)} bytes)")
        
        # Extract text based on file type
        extracted_text = extract_document_text(file_content, file.filename)
        
        # Generate summary
        case_summary = summarize_case(extracted_text)
        
        # Log successful processing
        logger.info(f"Successfully summarized case from {file.filename}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "Case summary generated successfully",
                "filename": file.filename,
                "summary": {
                    "case_overview": case_summary["case_overview"],
                    "key_facts": case_summary["key_facts"],
                    "legal_issues": case_summary["legal_issues"],
                    "simple_explanation": case_summary["simple_explanation"]
                },
                "document_length": case_summary["document_length"],
                "timestamp": case_summary["summarized_at"]
            }
        )
        
    except HTTPException:
        raise
    
    except Exception as e:
        logger.error(f"Unexpected error in case summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.get("/case-summary/info")
async def case_summary_info() -> JSONResponse:
    """
    Get information about the case summary service.
    
    Returns:
        Service information and supported formats
    """
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "service": "Case File Summarizer",
            "supported_formats": list(ALLOWED_FORMATS),
            "max_file_size_mb": MAX_FILE_SIZE // (1024 * 1024),
            "max_pages": MAX_PAGES,
            "endpoint": "POST /api/v1/case-summary",
            "description": "Upload legal case documents and receive AI-generated simplified summaries"
        }
    )
