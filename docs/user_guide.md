# User guide

For the doctor (or anyone checking a record). Five minutes to learn.

## Start the screen

```bash
pip install -r requirements.txt
streamlit run app.py
```

The screen opens in your browser. To use the AI, set `GEMINI_API_KEY` before starting it (a free key from Google AI Studio). Without a key, the rules still work.

## Structure a note

1. **Choose the extractor** in the left panel:
   - **Rules**: no AI, instant, never sends the note anywhere.
   - **Gemini**: better on free-style writing, takes a few seconds, sends the note to Google.
2. **Choose the note**: an example from the list, a `.txt` file you open, or text you paste into the box.
3. Press **Structure the note**.

## Check and correct

The record has 7 fields: main complaint, symptoms, medical history, medications, allergies, exams ordered, follow-up.

- Each item shows the **sentence of the note it came from**. Read it to confirm the item.
- **Wrong item**: click its cell and retype it, or select the row and delete it.
- **Missing item**: add a row at the bottom of the table.
- **"Not mentioned"** means the note doesn't say. Nothing is ever guessed.
- If an item you typed is not found in the note, a yellow warning names it. It may be a typo, or a fact that isn't in the note: check before exporting.

## Export

Press **Export JSON**. The file holds the 7 fields, each item with its source sentence, as you corrected them.

## Limits

- The tool reads English consultation notes.
- The anti-invention check proves the words of each item are in the note. It doesn't prove the meaning is right (for example, a symptom the patient denies). The doctor's review is still required.
