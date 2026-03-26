"""
main.py
=======
FastAPI backend for MedBuddy.
Connects file upload → parser → gemini_handler → JSON response.

Run with:
    uvicorn main:app --reload --port 8000
"""

import os
import io
from typing import Optional

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
import io

from parser import parse, get_extension
from gemini_handler import get_medbuddy_response, get_medbuddy_response_from_image
from exporter import generate_pdf_export

from dotenv import load_dotenv
load_dotenv()

# ── App Setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="MedBuddy API",
    description="AI-powered medical document simplifier",
    version="1.0.0"
)

# ── CORS — allows frontend HTML files to call this API ────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Image MIME types ──────────────────────────────────────────────────────────
IMAGE_MIME_MAP = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


# ── HEALTH CHECK ──────────────────────────────────────────────────────────────
@app.get("/api/health")
def health_check():
    """Quick ping to verify the server is running."""
    return {"status": "ok", "message": "MedBuddy API is running"}


# ── MAIN ANALYZE ENDPOINT ─────────────────────────────────────────────────────
@app.post("/api/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    age: Optional[str] = Form(default="Not provided"),
    language: Optional[str] = Form(default="english")
):
    """
    Main endpoint. Accepts a medical document and returns simplified output.

    Form fields:
        file     : PDF, JPG, PNG, or TXT file
        age      : Patient age (optional)
        language : "english" or "hindi" (optional, default english)

    Returns:
        JSON with diagnosis, medications, side_effects,
        followup_checklist, family_summary, confidence_flags
    """

    # ── Read file bytes ───────────────────────────────────────────────────────
    try:
        file_bytes = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read uploaded file: {str(e)}")

    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    filename = file.filename or "upload"
    ext = get_extension(filename)

    # ── Route by file type ────────────────────────────────────────────────────
    try:
        if ext in IMAGE_MIME_MAP:
            # Image → Gemini Vision directly (best for handwritten prescriptions)
            mime_type = IMAGE_MIME_MAP[ext]
            result = get_medbuddy_response_from_image(
                image_bytes=file_bytes,
                mime_type=mime_type,
                age=age,
                language=language
            )

        elif ext == ".pdf":
            # PDF → try text extraction first
            extracted_text = parse(file_bytes, filename)
            result = get_medbuddy_response(
                extracted_text=extracted_text,
                age=age,
                language=language
            )

        elif ext == ".txt":
            # Plain text → direct
            extracted_text = parse(file_bytes, filename)
            result = get_medbuddy_response(
                extracted_text=extracted_text,
                age=age,
                language=language
            )

        else:
            raise HTTPException(
                status_code=415,
                detail=f"Unsupported file type: '{ext}'. Please upload PDF, JPG, PNG, or TXT."
            )

    except ValueError as e:
        # Validation errors from parser (file too large, bad OCR, etc.)
        raise HTTPException(status_code=422, detail=str(e))

    except RuntimeError as e:
        # Missing dependencies (pytesseract, pymupdf, etc.)
        raise HTTPException(status_code=500, detail=str(e))

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

    # ── Check for Gemini errors ───────────────────────────────────────────────
    if "error" in result:
        raise HTTPException(
            status_code=502,
            detail=f"AI processing failed: {result.get('detail', result['error'])}"
        )

    return JSONResponse(content=result)




# ── EXPORT ENDPOINT ───────────────────────────────────────────────────────────
@app.post("/api/export")
async def export_pdf(request: Request):
    """
    Accepts the MedBuddy JSON result and returns a downloadable PDF.
    Frontend sends: POST /api/export with JSON body
    """
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    try:
        pdf_bytes = generate_pdf_export(data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=MedBuddy_Report.pdf"}
    )

# ── RUN ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
