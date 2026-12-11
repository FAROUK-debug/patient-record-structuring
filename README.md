# Patient Record Structuring

![tests](https://github.com/FAROUK-debug/patient-record-structuring/actions/workflows/ci.yml/badge.svg)
> **Prototype — not for medical use.** All notes in this repo are fictional.

Turns a free-text consultation note into a structured patient record. Each field is shown next to the sentence it came from, anything missing is marked "not mentioned", and the doctor corrects the result before exporting it.

## Status

**Built:**
- The record format ([`schema.py`](schema.py)) and the anti-invention check ([`checks.py`](checks.py)).
- 50 fictional notes with hand-marked answers ([`data/`](data): 30 to build, 20 to test, rules in [`docs/annotation_guide.md`](docs/annotation_guide.md)).
- Two extractors filling the same record: rules ([`rules.py`](rules.py)) and Gemini ([`gemini.py`](gemini.py)).
- The doctor's review screen with JSON export ([`app.py`](app.py), guide in [`docs/user_guide.md`](docs/user_guide.md)).

Full write-up: [`docs/report.md`](docs/report.md).

## Results (20 unseen test notes)

| Field | Rules | Gemini |
|---|---|---|
| Main complaint | 75.0% | 86.8% |
| Symptoms | 36.4% | 94.3% |
| Medical history | 40.0% | 97.9% |
| Medications | 83.0% | 98.4% |
| Allergies | 87.0% | 100.0% |
| Exams ordered | 57.1% | 100.0% |
| Follow-up | 76.5% | 97.3% |
| **Overall F1** | **65.7%** | **96.1%** |
| Exact text only | 59.0% | 82.5% |
| Invented items | 0 / 96 | 0 / 165 |
| Time per note | under 1 ms | 7.0 s average, 15.0 s slowest |

Targets from the brief: F1 ≥ 80%, 0% invented, under 5 s per note. Gemini meets the first two. It missed the time target in this run, made while Google's servers were unstable; on the 30 build notes it averaged 2.2 s.

On the build notes, which the rules and prompt were tuned on, the rules score 84.8% and Gemini 98.4%. Unlike the rules, Gemini barely drops on unseen notes.

An item counts as found if it matches the answer or one contains the other as whole words. The exact score is shown because that rule is generous.

Every Gemini item passes the anti-invention check before the doctor sees it. That check has a limit: it proves the words are in the note, not that the meaning is right. "Not allergic to penicillin" contains the word "penicillin", so the doctor's review stays required.

## Run it

Needs Python 3.10 or newer.

```bash
pip install -r requirements-dev.txt
pytest -q
python -m scripts.evaluate                      # rules
python -m scripts.evaluate --extractor gemini   # needs GEMINI_API_KEY
streamlit run app.py                            # the review screen
```

Gemini's raw answers are saved in [`results/`](results); `--saved` scores them again without new calls.
