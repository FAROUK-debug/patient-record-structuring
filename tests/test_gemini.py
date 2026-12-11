"""The Gemini extractor, with a fake client: no network, no key."""

import json
from types import SimpleNamespace

import gemini
from schema import PatientRecord

NOTE = "Seen for a cough. He takes amlodipine 5 mg once daily."


def fake_client(answer: dict):
    reply = SimpleNamespace(text=json.dumps(answer))
    return SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kwargs: reply))


def test_prompt_carries_the_annotation_guide():
    assert "Field rules" in gemini.PROMPT


def test_invented_items_are_dropped_and_real_ones_kept():
    answer = {
        "main_complaint": [{"value": "cough", "source": "Seen for a cough."}],
        # value not in its sentence
        "medications": [{"value": "lisinopril", "source": "He takes amlodipine 5 mg once daily."},
                        {"value": "amlodipine 5 mg once daily", "source": "He takes amlodipine 5 mg once daily."}],
        # sentence not in the note
        "allergies": [{"value": "penicillin", "source": "Allergic to penicillin."}],
    }
    raw = gemini.ask(NOTE, client=fake_client(answer))
    record = gemini.keep_supported(raw, NOTE)
    assert record.display("main_complaint") == "cough"
    assert record.display("medications") == "amlodipine 5 mg once daily"
    assert record.display("allergies") == "not mentioned"


def test_empty_answer_is_a_valid_empty_record():
    assert gemini.ask(NOTE, client=fake_client({})) == PatientRecord()


def test_busy_gemini_is_retried(monkeypatch):
    from google.genai import errors

    monkeypatch.setattr(gemini, "RETRY_WAITS", (0, None))
    calls = []

    def generate_content(**kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise errors.ServerError(503, {"error": {"message": "overloaded"}})
        return SimpleNamespace(text="{}")

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    assert gemini.ask(NOTE, client=client) == PatientRecord()
    assert len(calls) == 2
