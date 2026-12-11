# Technical report

Doctoline AI PEP, Project 01: Patient Record Structuring. All notes are fictional.

## 1. Goal

Turn a free-text consultation note into a structured record with 7 fields (main complaint, symptoms, medical history, medications, allergies, exams ordered, follow-up). Each item is shown next to the sentence it came from, missing information is "not mentioned", and the doctor corrects the record before exporting JSON.

**Targets from the brief:** F1 ≥ 80%, invented information 0%, under 5 s per note.

## 2. Data

50 fictional English notes written in varied styles (full prose, terse "c/o" notes, headed sections, abbreviations). Each was marked by hand following [`annotation_guide.md`](annotation_guide.md).

- **Build set** (30 notes): used to write the rules and the prompt.
- **Test set** (20 notes): kept unseen, scored once at the end.

## 3. Method

**Record format** ([`schema.py`](../schema.py)): every field is a list of items, every item is `value` + `source` sentence. An empty list means "not mentioned".

**Anti-invention check** ([`checks.py`](../checks.py)): an item is kept only if its source sentence is in the note and its value is in that sentence (whole words, case and spacing ignored). It runs on every output.

**Two extractors** fill the same format:

| | Rules ([`rules.py`](../rules.py)) | Gemini ([`gemini.py`](../gemini.py)) |
|---|---|---|
| How | Section labels, keyword patterns, negation and family-history handling | `gemini-3.5-flash-lite`, temperature 0, the record schema as structured output, the annotation guide as instructions |
| Invention | Impossible: every value is cut from the note | Possible in theory: the check removes any unsupported item before the doctor sees it |
| Data leaves the machine | No | Yes, the note goes to Google |

**Review screen** ([`app.py`](../app.py), Streamlit): choose an extractor, structure the note, correct each field in an editable table next to its source sentence, export JSON. Items the doctor adds or edits are checked again, and anything not found in the note is flagged.

## 4. Scoring

An item counts as found if it equals the hand-marked answer or one contains the other as whole words ("increased thirst" vs "increased thirst for two months"). Because that rule is generous, an exact-text score is reported too. F1 combines items found, wrong and missed.

## 5. Results on the build set (30 notes)

| Field | Rules | Gemini |
|---|---|---|
| Main complaint | 85.7% | 98.5% |
| Symptoms | 43.6% | 97.7% |
| Medical history | 79.4% | 97.1% |
| Medications | 93.8% | 99.0% |
| Allergies | 90.0% | 100.0% |
| Exams ordered | 98.6% | 98.6% |
| Follow-up | 94.1% | 98.2% |
| **Overall F1** | **84.8%** | **98.4%** |
| Overall, exact text | 74.4% | 81.6% |
| Invented items | 0 / 197 | 0 / 246 (none caught by the check either) |
| Time per note | 1 ms | 2.2 s average, 8.8 s slowest |

Both pass the F1 target on these notes. Rules were written from these notes and the Gemini prompt was adjusted once on them (see 6), so these scores are optimistic: the test set (section 8) gives the honest figure.

## 6. Error analysis

**Rules** miss what they have no pattern for: symptoms written in free prose ("He also reports a sore throat") are the weakest field.

**Gemini, first prompt** (96.7%): 13 misses, most of them stated absences in the history ("No PMH", "nil", "otherwise healthy"). The guide counts these as items because "no history" is not the same as "not asked". One sentence restating that rule in the prompt raised the score to 98.4%.

**Remaining Gemini errors** are boundary choices, not inventions: it sometimes keeps a qualifier ("throbbing left-sided headaches" instead of "headaches") or lists advice as an exam ("headache diary"). This is why the exact-text score is lower.

**Speed:** 2.2 s on average is within target on these notes; the test run was slower (section 8). The screen shows the time taken, and the rules are always available as an instant fallback.

## 7. Limits

- The anti-invention check proves the words are in the note, not that the meaning is right. A denied fact still contains its words, so the doctor's review stays required.
- English notes only.
- 50 fictional notes is a small set. Real notes will be messier.
- With Gemini, the note is sent to Google. Real patient data needs the hospital's approval and a paid key with no data reuse, or the rules alone.

## 8. Results on the test set (20 unseen notes)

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
| Overall, exact text | 59.0% | 82.5% |
| Invented items | 0 / 96 | 0 / 165 (none caught by the check either) |
| Time per note | under 1 ms | 7.0 s average, 6.7 s median, 15.0 s slowest |

Neither the rules nor the prompt was changed after seeing these scores. Google's errors interrupted the Gemini run, so it was completed in several sittings; each note's first answer was kept.

| Target | Rules | Gemini |
|---|---|---|
| F1 ≥ 80% | missed (65.7%) | **met (96.1%)** |
| Invented 0% | met | **met** |
| Under 5 s per note | met | missed in this run (7 of 20 notes under 5 s) |

**Accuracy:** the rules lose 19 points on unseen notes because their patterns only cover wording they were written for. Gemini loses 2.

**Time:** the same model and prompt averaged 2.2 s on the build set (29 of 30 notes under 5 s). The test run took place while Google was returning errors, and the time counts any automatic retry wait, so a busy service is the likely cause. It is a real limit of depending on a free online service.
