"""
app.py — The doctor's review screen.
Run: streamlit run app.py

Pick or paste a note, structure it with the rules or with Gemini, correct each field next
to the sentence it came from, then export the record as JSON.
"""

import os
import time
from pathlib import Path

import pandas as pd
import streamlit as st

import gemini
import rules
from checks import unsupported_items
from schema import FIELDS, NOT_MENTIONED, Item, PatientRecord

EXAMPLES = Path(__file__).parent / "data" / "build"
EXTRACTORS = {"Rules (no AI, instant)": rules.extract, "Gemini (AI)": gemini.extract}

st.set_page_config(page_title="Patient record", layout="wide")
st.title("Patient record structuring")
st.caption("Every item shows the sentence it came from. Check it, correct it, then export. "
           "Empty fields mean the note doesn't say: nothing is guessed.")

with st.sidebar:
    method = st.radio("Extractor", list(EXTRACTORS))
    if method.startswith("Gemini") and not os.getenv("GEMINI_API_KEY"):
        st.warning("GEMINI_API_KEY is not set: Gemini can't run.")
    example = st.selectbox("Example note", [p.stem for p in sorted(EXAMPLES.glob("*.txt"))])
    upload = st.file_uploader("Or open a note (.txt)", type="txt")

source_name = Path(upload.name).stem if upload else example
default = upload.getvalue().decode("utf-8", errors="replace") if upload else (EXAMPLES / f"{example}.txt").read_text(encoding="utf-8")
note = st.text_area("Consultation note", default, height=180, key=f"note-{source_name}-{hash(default)}")

if st.button("Structure the note", type="primary", disabled=not note.strip()):
    started = time.perf_counter()
    try:
        st.session_state.record = EXTRACTORS[method](note)
        st.session_state.made = (note, method, time.perf_counter() - started)
        st.session_state.version = st.session_state.get("version", 0) + 1  # fresh tables for a fresh record
    except Exception as e:  # shown to the doctor; the screen stays usable
        st.error(f"Could not structure the note: {e}")

if "record" in st.session_state:
    made_from, made_by, seconds = st.session_state.made
    if made_from != note:
        # Never show or export one patient's record under another patient's note.
        st.info("The note changed. Press the button to structure this one.")
        st.stop()
    st.success(f"Structured by {made_by.split(' (')[0]} in {seconds:.2f} s. Check each field below.")

    record = st.session_state.record
    fields = {}
    for field in FIELDS:
        st.subheader(field.replace("_", " ").capitalize())
        rows = [item.model_dump() for item in getattr(record, field)]
        if not rows:
            st.caption(f"{NOT_MENTIONED.capitalize()}. Add a row if the note does say it.")
        edited = st.data_editor(
            pd.DataFrame(rows, columns=["value", "source"], dtype=str), key=f"{field}-{st.session_state.version}", num_rows="dynamic",
            width="stretch",
            column_config={"value": st.column_config.TextColumn("Value", width="medium"),
                           "source": st.column_config.TextColumn("Source sentence", width="large")},
        )
        fields[field] = [Item(value=r["value"], source=r["source"].strip() or r["value"])
                         for r in edited.fillna("").to_dict("records") if r["value"].strip()]

    checked = PatientRecord(**fields)
    for problem in unsupported_items(checked, note):
        st.warning(f"Not found in the note, please check: {problem}")
    st.download_button("Export JSON", checked.model_dump_json(indent=2), file_name=f"{source_name}_record.json",
                       mime="application/json", type="primary")
