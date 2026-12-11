"""The review screen, run headless with the rules extractor (no key needed)."""

from streamlit.testing.v1 import AppTest


def test_structure_a_note_with_rules_and_get_the_tables():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception
    assert "Structured by Rules" in at.success[0].value
    assert len(at.dataframe) == 7  # one editable table per field
    assert len(at.get("download_button")) == 1
    assert not at.warning  # rules output passes the anti-invention check


def test_changing_the_note_hides_the_previous_patients_record():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.button[0].click().run()
    at.selectbox[0].set_value("n002").run()
    assert not at.exception
    assert not at.dataframe
    assert not at.get("download_button")
