import json
import os
import base64
from typing import Optional
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# ── Configure Gemini ──────────────────────────────────────────────────────────
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# ── Model ─────────────────────────────────────────────────────────────────────
GEMINI_MODEL = "gemini-2.5-flash"

# ── System Prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
You are MedBuddy, a medical document simplification assistant.

Your ONLY job is to read the medical document provided and simplify it
for a patient with no medical background.

STRICT RULES — violating any of these is a critical failure:
1. ONLY use information present in the document. Never add outside knowledge
   except for side effects (which are standard pharmacological facts).
2. NEVER suggest alternative medicines or additional treatments.
3. NEVER guess or infer a value that is not clearly written. If a field is
   missing, set its value to "Not mentioned in document".
4. Medicine names, dosages, and timings must be copied EXACTLY as written
   before being simplified.
5. Do NOT add warnings, disclaimers, or advice that the doctor did not write.
6. For side_effects: list only the top 2-3 most common side effects of each
   medicine. Keep it factual and brief.
7. You must respond ONLY in valid JSON. No extra text, no markdown fences,
   no explanation outside the JSON.
"""

# ── Shared Prompt Instructions ────────────────────────────────────────────────
EXTRACTION_INSTRUCTIONS = """
Extract and simplify this document into the following JSON structure exactly.
If any field is not present in the document, use "Not mentioned in document".
If language is "hindi", translate the plain language fields to Hindi but keep
medicine names, dosages and timings in English.

Return ONLY this JSON, nothing else:

{{
  "diagnosis": "Plain language explanation of the condition (max 3 sentences, explain like talking to a friend)",
  "original_diagnosis": "Exact diagnosis text copied from the document",
  "medications": [
    {{
      "name": "Medicine name exactly as written",
      "dosage": "Dosage exactly as written",
      "timing": "When to take it in plain language",
      "duration": "How many days exactly as written"
    }}
  ],
  "side_effects": [
    {{
      "medicine": "Medicine name",
      "watch_for": ["Side effect 1", "Side effect 2"],
      "call_doctor_if": "Most critical warning sign"
    }}
  ],
  "followup_checklist": [
    {{ "item": "Test or instruction from document", "done": false }}
  ],
  "family_summary": "One sentence a family member can understand immediately",
  "language": "{language}"
}}
"""

# ── Confidence Checker ────────────────────────────────────────────────────────
def add_confidence_flags(result: dict) -> dict:
    """
    Adds a confidence_flags field to the result.
    Flags any field that contains 'Not mentioned in document'
    so the UI can warn the user.
    """
    flags = []

    if "Not mentioned" in result.get("diagnosis", ""):
        flags.append("diagnosis")

    if "Not mentioned" in result.get("original_diagnosis", ""):
        flags.append("original_diagnosis")

    for med in result.get("medications", []):
        for field in ["name", "dosage", "timing", "duration"]:
            if "Not mentioned" in str(med.get(field, "")):
                flags.append(f"medication_{field}")

    if not result.get("followup_checklist"):
        flags.append("followup_checklist")

    if "Not mentioned" in result.get("family_summary", ""):
        flags.append("family_summary")

    result["confidence_flags"] = flags
    return result


# ── JSON Parser ───────────────────────────────────────────────────────────────
def parse_gemini_response(raw_text: str) -> dict:
    """
    Safely parses Gemini's raw text response into a dict.
    Handles cases where Gemini adds markdown fences despite instructions.
    """
    raw_text = raw_text.strip()

    # Strip markdown fences if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    return json.loads(raw_text)


# ── Gemini Config ─────────────────────────────────────────────────────────────
def get_gemini_config() -> types.GenerateContentConfig:
    return types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0.1,
        max_output_tokens=8192,
    )


# ── TEXT HANDLER — for typed PDFs and plain text ──────────────────────────────
def get_medbuddy_response(
    extracted_text: str,
    age: Optional[str] = "Not provided",
    language: str = "english"
) -> dict:
    """
    Takes extracted text from a medical document and returns
    a structured JSON response with all 5 MedBuddy output sections.

    Use this for: typed PDFs, plain text files.

    Args:
        extracted_text : Raw text extracted from the uploaded document
        age            : Patient age (optional)
        language       : "english" or "hindi"

    Returns:
        dict with all MedBuddy output sections + confidence_flags
    """
    language = language.lower().strip()
    if language not in ["english", "hindi"]:
        language = "english"

    if not age or str(age).strip() == "":
        age = "Not provided"

    instructions = EXTRACTION_INSTRUCTIONS.format(language=language)

    user_prompt = f"""
A patient has uploaded their medical document.
Patient age: {age}
Output language: {language}

DOCUMENT TEXT:
---
{extracted_text.strip()}
---

{instructions}
"""

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=get_gemini_config()
        )

        result = parse_gemini_response(response.text)
        result = add_confidence_flags(result)
        return result

    except json.JSONDecodeError as e:
        return {
            "error": "Failed to parse AI response as JSON",
            "detail": str(e),
            "raw_response": response.text if 'response' in locals() else "No response"
        }
    except Exception as e:
        return {
            "error": "Gemini API call failed",
            "detail": str(e)
        }


# ── IMAGE HANDLER — for handwritten prescriptions and scanned images ──────────
def get_medbuddy_response_from_image(
    image_bytes: bytes,
    mime_type: str,
    age: Optional[str] = "Not provided",
    language: str = "english"
) -> dict:
    """
    Sends image directly to Gemini Vision — no OCR needed.
    Gemini reads handwriting far better than Tesseract.

    Use this for: JPG/PNG prescriptions, scanned image PDFs.

    Args:
        image_bytes : Raw bytes of the image file
        mime_type   : "image/jpeg" or "image/png"
        age         : Patient age (optional)
        language    : "english" or "hindi"

    Returns:
        dict with all MedBuddy output sections + confidence_flags
    """
    language = language.lower().strip()
    if language not in ["english", "hindi"]:
        language = "english"

    if not age or str(age).strip() == "":
        age = "Not provided"

    instructions = EXTRACTION_INSTRUCTIONS.format(language=language)

    text_prompt = f"""
A patient has uploaded a photo of their handwritten medical prescription.
Patient age: {age}
Output language: {language}

Please read all the handwritten text in this image carefully, including:
- Doctor's diagnosis or condition notes
- All medicine names, dosages, and timings
- Any follow-up instructions or advice

{instructions}
"""

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                types.Part.from_text(text=text_prompt)
            ],
            config=get_gemini_config()
        )

        result = parse_gemini_response(response.text)
        result = add_confidence_flags(result)
        return result

    except json.JSONDecodeError as e:
        return {
            "error": "Failed to parse AI response as JSON",
            "detail": str(e),
            "raw_response": response.text if 'response' in locals() else "No response"
        }
    except Exception as e:
        return {
            "error": "Gemini API call failed",
            "detail": str(e)
        }


# ── Quick Test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    # Test with image: python gemini_handler.py image path/to/prescription.jpg
    # Test with text:  python gemini_handler.py text
    if len(sys.argv) > 1 and sys.argv[1] == "image":
        filepath = sys.argv[2]
        ext = filepath.rsplit(".", 1)[-1].lower()
        mime = "image/jpeg" if ext in ["jpg", "jpeg"] else "image/png"

        with open(filepath, "rb") as f:
            image_bytes = f.read()

        print(f"\n🖼️  Testing image vision on: {filepath}")
        print("-" * 50)
        result = get_medbuddy_response_from_image(
            image_bytes=image_bytes,
            mime_type=mime,
            age="65",
            language="english"
        )
    else:
        # Default text test
        sample_text = """
        Patient: Rahul Sharma, Age: 34
        Diagnosis: Acute Pharyngitis with mild tonsillar exudate

        Rx:
        1. Tab. Amoxicillin 500mg - 1 tab TDS x 7 days (after food)
        2. Tab. Paracetamol 650mg - 1 tab SOS for fever/pain
        3. Syp. Benadryl 10ml - BD x 5 days (at bedtime)

        Advice:
        - Complete the full course of antibiotics
        - Avoid cold drinks and ice cream
        - Throat culture after 10 days if no improvement
        - Return immediately if breathing difficulty or high fever > 103F
        """
        print("\n📄 Testing with sample text...")
        print("-" * 50)
        result = get_medbuddy_response(
            extracted_text=sample_text,
            age="34",
            language="english"
        )

    print(json.dumps(result, indent=2, ensure_ascii=False))
