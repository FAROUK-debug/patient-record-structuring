"""
gemini.py — Second version of the extractor: Gemini fills the same record.

The model gets the same annotation guide the hand-marked answers follow. Its answer is
then passed through the anti-invention check: any item whose words or sentence are not
in the note is dropped, so the doctor never sees it.
Needs GEMINI_API_KEY. GEMINI_MODEL picks the model.
"""

import os
import time
from pathlib import Path

from checks import unsupported_items
from schema import FIELDS, PatientRecord

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
RETRY_WAITS = (5, 20, None)  # seconds before each retry; None = give up
GUIDE = (Path(__file__).parent / "docs" / "annotation_guide.md").read_text(encoding="utf-8")
PROMPT = (
    "You turn a doctor's consultation note into a structured patient record, following this guide.\n\n"
    f"{GUIDE}\n\n"
    "Copy every value and every source word for word from the note: no spelling fixes, no synonyms, "
    "no translation. Leave a field empty when the note doesn't say. Never add anything the note does not state. "
    "A stated absence is an item, copied as written: \"No PMH\", \"nil\", \"otherwise healthy\", \"takes no medicines\", "
    "\"NKDA\" (except denied symptoms, which are left out).\n\n"
    "Note:\n"
)


class GeminiError(RuntimeError):
    pass


def ask(note: str, client=None) -> PatientRecord:
    """Gemini's answer as it came, before the anti-invention check."""
    from google import genai
    from google.genai import errors, types

    key = os.getenv("GEMINI_API_KEY")
    if client is None and not key:
        raise GeminiError("GEMINI_API_KEY is not set.")
    client = client or genai.Client(api_key=key)
    for wait in RETRY_WAITS:
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=PROMPT + note,
                config=types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                    response_json_schema=PatientRecord.model_json_schema(),
                    http_options=types.HttpOptions(timeout=60_000),
                ),
            )
            return PatientRecord.model_validate_json(response.text or "")
        except errors.APIError as e:
            # 429 = rate limit, 5xx = Google busy: both pass after a short wait.
            if wait is None or not (e.code == 429 or e.code >= 500):
                hint = " Wait a minute and try again." if e.code == 429 or e.code >= 500 else ""
                raise GeminiError(f"Gemini failed (HTTP {e.code}).{hint}") from None
            time.sleep(wait)


def keep_supported(record: PatientRecord, note: str) -> PatientRecord:
    """Drop every item the note doesn't back up."""
    return PatientRecord(**{
        field: [item for item in getattr(record, field)
                if not unsupported_items(PatientRecord(**{field: [item]}), note)]
        for field in FIELDS
    })


def extract(note: str) -> PatientRecord:
    return keep_supported(ask(note), note)
