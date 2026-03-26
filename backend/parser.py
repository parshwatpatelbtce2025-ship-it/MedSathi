"""
parser.py
=========
Your responsibility: read any uploaded medical document and return
clean, usable text that gemini_handler.py can process.

Supports:
  - Normal PDF  (text-based)    → PyMuPDF
  - Scanned PDF (image-based)   → pdf2image + Tesseract OCR
  - Image       (JPG / PNG)     → Tesseract OCR  (with preprocessing)
  - Plain text  (.txt)          → direct read

Install dependencies:
    pip install pymupdf pdf2image pytesseract pillow

Also install Tesseract on your system:
    Ubuntu  : sudo apt install tesseract-ocr
    macOS   : brew install tesseract
    Windows : https://github.com/UB-Mannheim/tesseract/wiki
"""

import io
import re
import os

# ─────────────────────────────────────────────────────────────
# CONSTANTS — file size and type limits
# ─────────────────────────────────────────────────────────────

MAX_FILE_SIZE_MB = 10
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".txt"}

# Windows Tesseract path — change this if installed elsewhere
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


# ─────────────────────────────────────────────────────────────
# 1. MAIN ENTRY POINT
# ─────────────────────────────────────────────────────────────

def parse(file_bytes: bytes, filename: str) -> str:
    """
    Master function. Accepts raw file bytes + filename.
    Returns a single clean string of extracted text.
    """
    check_file(file_bytes, filename)
    ext = get_extension(filename)

    if ext == ".txt":
        raw_text = extract_txt(file_bytes)
    elif ext == ".pdf":
        raw_text = extract_pdf(file_bytes)
    elif ext in {".jpg", ".jpeg", ".png"}:
        raw_text = extract_image(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    cleaned = clean_text(raw_text)
    validate_text(cleaned, filename)
    return cleaned


# ─────────────────────────────────────────────────────────────
# 2. SAFETY CHECKS
# ─────────────────────────────────────────────────────────────

def check_file(file_bytes: bytes, filename: str) -> None:
    """Validates file before processing. Checks size, extension, not empty."""
    if not file_bytes:
        raise ValueError("Uploaded file is empty.")

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise ValueError(
            f"File too large: {size_mb:.1f} MB. Maximum allowed is {MAX_FILE_SIZE_MB} MB."
        )

    ext = get_extension(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"File type '{ext}' is not supported. "
            f"Please upload: {', '.join(ALLOWED_EXTENSIONS)}"
        )


def get_extension(filename: str) -> str:
    """Returns lowercase file extension e.g. '.pdf' from 'report.PDF'"""
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[-1].lower()


# ─────────────────────────────────────────────────────────────
# 3. PDF EXTRACTOR
# ─────────────────────────────────────────────────────────────

def extract_pdf(file_bytes: bytes) -> str:
    """
    Extracts text from a PDF file.
    Tries PyMuPDF first. Falls back to OCR if PDF is scanned.
    """
    try:
        import fitz
    except ImportError:
        raise RuntimeError("PyMuPDF not installed. Run: pip install pymupdf")

    text_parts = []

    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text()
            text_parts.append(page_text)

    full_text = "\n".join(text_parts).strip()

    if is_scanned_pdf(full_text):
        full_text = extract_scanned_pdf(file_bytes)

    return full_text


def is_scanned_pdf(extracted_text: str) -> bool:
    """
    Returns True if PDF appears to be scanned (image-based).
    Scanned PDFs have almost no embedded text.
    """
    return len(extracted_text.strip()) < 50


def extract_scanned_pdf(file_bytes: bytes) -> str:
    """
    Fallback for scanned PDFs.
    Uses PyMuPDF to extract page images directly — no poppler needed.
    """
    import fitz
    from PIL import Image

    text_parts = []

    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page_num in range(len(doc)):
            page = doc[page_num]

            # Render page as image at 200 DPI
            mat = fitz.Matrix(200/72, 200/72)
            pix = page.get_pixmap(matrix=mat, colorspace=fitz.csGRAY)

            # Convert to PIL Image
            image = Image.frombytes("L", [pix.width, pix.height], pix.samples)

            # Preprocess and OCR
            processed = preprocess_image(image)
            page_text = run_ocr(processed)
            text_parts.append(page_text)

    return "\n\n".join(text_parts)


# ─────────────────────────────────────────────────────────────
# 4. IMAGE EXTRACTOR
# ─────────────────────────────────────────────────────────────

def extract_image(file_bytes: bytes) -> str:
    """
    Extracts text from a prescription photo (JPG or PNG).
    Preprocesses the image first for better OCR accuracy.
    """
    try:
        from PIL import Image
    except ImportError:
        raise RuntimeError("Pillow not installed. Run: pip install pillow")

    image = Image.open(io.BytesIO(file_bytes))
    processed = preprocess_image(image)
    return run_ocr(processed)


def preprocess_image(image):
    """
    Improves image quality before OCR.

    Steps:
    1. Convert to greyscale — OCR works better on B&W
    2. Resize if too small — small images give bad results
    3. Sharpen edges — makes text boundaries clearer
    4. Boost contrast — makes dark text stand out from background
    """
    from PIL import Image, ImageFilter, ImageEnhance

    # Step 1: greyscale
    image = image.convert("L")

    # Step 2: resize if too small
    width, height = image.size
    if width < 1000:
        scale_factor = 1000 / width
        new_width = int(width * scale_factor)
        new_height = int(height * scale_factor)
        image = image.resize((new_width, new_height), Image.LANCZOS)

    # Step 3: sharpen twice for stronger effect
    image = image.filter(ImageFilter.SHARPEN)
    image = image.filter(ImageFilter.SHARPEN)

    # Step 4: boost contrast
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(2.0)

    return image


def run_ocr(image) -> str:
    """
    Runs Tesseract OCR on a preprocessed PIL Image.
    Supports English + Hindi mixed documents.
    """
    try:
        import pytesseract
    except ImportError:
        raise RuntimeError(
            "pytesseract not installed. Run: pip install pytesseract\n"
            "Also install Tesseract: https://github.com/UB-Mannheim/tesseract/wiki"
        )

    # Fix 1: Set Tesseract path for Windows
    if os.name == "nt" and os.path.exists(TESSERACT_PATH):
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

    # Fix 2: Support English + Hindi mixed documents
    # Falls back to English only if Hindi language pack not installed
    try:
        text = pytesseract.image_to_string(image, lang="eng+hin")
    except Exception:
        text = pytesseract.image_to_string(image, lang="eng")

    return text.strip()


# ─────────────────────────────────────────────────────────────
# 5. PLAIN TEXT EXTRACTOR
# ─────────────────────────────────────────────────────────────

def extract_txt(file_bytes: bytes) -> str:
    """
    Reads a plain .txt file.
    Tries UTF-8 first, falls back to latin-1.
    """
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1", errors="ignore")


# ─────────────────────────────────────────────────────────────
# 6. TEXT CLEANING
# ─────────────────────────────────────────────────────────────

def clean_text(raw_text: str) -> str:
    """
    Cleans raw extracted text before sending to Gemini.

    Removes:
    - Lines that are just dashes/dots/underscores (table borders)
    - Lines shorter than 2 characters (OCR noise)
    - Multiple consecutive blank lines
    - Extra spaces inside lines
    """
    if not raw_text:
        return ""

    lines = raw_text.splitlines()
    cleaned_lines = []

    for line in lines:
        line = line.strip()

        # Skip decorative lines like ----  ....  _____
        if re.match(r'^[\-_=\.\*\#\|]{3,}$', line):
            continue

        # Skip very short lines (OCR noise)
        if len(line) < 2:
            continue

        # Collapse multiple spaces into one
        line = re.sub(r' {2,}', ' ', line)

        cleaned_lines.append(line)

    cleaned = "\n".join(cleaned_lines)

    # Collapse 3+ blank lines into 2
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)

    return cleaned.strip()


# ─────────────────────────────────────────────────────────────
# 7. TEXT VALIDATION
# ─────────────────────────────────────────────────────────────

def validate_text(text: str, filename: str) -> None:
    """
    Final quality check. Raises ValueError if text is too short
    or is mostly symbols (sign that OCR completely failed).
    """
    if len(text.strip()) < 30:
        raise ValueError(
            f"Could not extract enough text from '{filename}'. "
            "If this is a scanned document or photo, please ensure "
            "the image is clear and well-lit."
        )

    total_chars = len(text)
    letter_chars = sum(1 for c in text if c.isalpha())
    letter_ratio = letter_chars / total_chars if total_chars > 0 else 0

    if letter_ratio < 0.4:
        raise ValueError(
            f"Text extracted from '{filename}' appears to be mostly symbols or noise. "
            "Please upload a clearer image or a text-based PDF."
        )


# ─────────────────────────────────────────────────────────────
# 8. UTILITY: FILE INFO
# ─────────────────────────────────────────────────────────────

def get_file_info(file_bytes: bytes, filename: str) -> dict:
    """
    Returns basic metadata about the uploaded file.
    Useful for logging.
    """
    ext = get_extension(filename)
    size_kb = round(len(file_bytes) / 1024, 1)

    file_type_map = {
        ".pdf": "PDF document",
        ".jpg": "JPEG image",
        ".jpeg": "JPEG image",
        ".png": "PNG image",
        ".txt": "Plain text",
    }

    return {
        "filename": filename,
        "extension": ext,
        "size_kb": size_kb,
        "type": file_type_map.get(ext, "Unknown"),
    }


# ─────────────────────────────────────────────────────────────
# 9. QUICK TEST
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    # Usage: python parser.py path/to/file.pdf
    if len(sys.argv) < 2:
        print("Usage: python parser.py <path_to_file>")
        print("Example: python parser.py tests/sample_prescriptions/sample.pdf")
        sys.exit(1)

    filepath = sys.argv[1]

    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        sys.exit(1)

    filename = os.path.basename(filepath)

    with open(filepath, "rb") as f:
        file_bytes = f.read()

    print(f"\n📄 Parsing: {filename}")
    print(f"📦 Size: {round(len(file_bytes)/1024, 1)} KB")
    print("-" * 50)

    try:
        extracted = parse(file_bytes, filename)
        print("✅ Extraction successful\n")
        print(extracted)
    except ValueError as e:
        print(f"❌ Validation error: {e}")
    except RuntimeError as e:
        print(f"❌ Runtime error: {e}")
