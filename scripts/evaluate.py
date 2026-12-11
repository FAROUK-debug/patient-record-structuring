"""
evaluate.py — Score the extractor against the hand-marked answers.
Run: python -m scripts.evaluate                      (rules, build notes)
     python -m scripts.evaluate --extractor gemini   (needs GEMINI_API_KEY)
     python -m scripts.evaluate --extractor gemini --saved   (score the saved answers again, no calls)
     python -m scripts.evaluate --extractor gemini --resume  (call only for notes not saved yet)
     python -m scripts.evaluate --split test

Gemini's answers are saved in results/, raw (before the anti-invention check), so a score can
be checked again without new calls. "caught" counts the items the check removed.

An item counts as found if it equals the answer or one contains the other as whole
words ("increased thirst" and "increased thirst for two months"). The exact line
counts only identical text, so it shows what that leniency adds.
"""

import argparse
import json
import re
import time
from pathlib import Path

import gemini
import rules
from checks import unsupported_items
from schema import FIELDS, PatientRecord

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
SECONDS_BETWEEN_CALLS = 4  # free-tier rate limit


def _norm(text: str) -> str:
    return " ".join(text.casefold().split())


def _same(a: str, b: str) -> bool:
    short, long = sorted((_norm(a), _norm(b)), key=len)
    return re.search(rf"(?<!\w){re.escape(short)}(?!\w)", long) is not None


def _exact(a: str, b: str) -> bool:
    return _norm(a) == _norm(b)


def count(predicted: list[str], expected: list[str], same=_same) -> tuple[int, int, int]:
    """Return (true positives, false positives, false negatives). Each answer matches once."""
    left = list(expected)
    hits = 0
    for value in predicted:
        match = next((e for e in left if same(value, e)), None)
        if match is not None:
            left.remove(match)
            hits += 1
    return hits, len(predicted) - hits, len(left)


def f1(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="build", choices=["build", "test"])
    parser.add_argument("--extractor", default="rules", choices=["rules", "gemini"])
    parser.add_argument("--saved", action="store_true", help="gemini: score the saved answers, without calling Gemini")
    parser.add_argument("--resume", action="store_true", help="gemini: keep saved answers, call only for the others")
    args = parser.parse_args()
    saved_path = RESULTS / f"{args.split}_gemini.json"
    saved = json.loads(saved_path.read_text(encoding="utf-8")) if args.saved or (args.resume and saved_path.exists()) else {}
    calls = 0

    totals = {field: [0, 0, 0] for field in FIELDS}
    exact = [0, 0, 0]
    invented = items = caught = 0
    paths = sorted((DATA / args.split).glob("*.txt"))
    seconds = []
    for path in paths:
        note = path.read_text(encoding="utf-8")
        answer = PatientRecord.model_validate_json(path.with_suffix(".json").read_text(encoding="utf-8"))
        started = time.perf_counter()
        if args.extractor == "rules":
            record = rules.extract(note)
        else:
            if path.stem in saved and (args.saved or args.resume):
                raw = PatientRecord.model_validate(saved[path.stem]["record"])
            else:
                if calls:
                    time.sleep(SECONDS_BETWEEN_CALLS)
                calls += 1
                started = time.perf_counter()
                raw = gemini.ask(note)
                saved[path.stem] = {"seconds": round(time.perf_counter() - started, 2), "record": raw.model_dump()}
                RESULTS.mkdir(exist_ok=True)  # saved after every call, so a failed run can --resume
                saved_path.write_text(json.dumps(saved, ensure_ascii=False, indent=2), encoding="utf-8")
            caught += len(unsupported_items(raw, note))
            record = gemini.keep_supported(raw, note)
        seconds.append(saved[path.stem]["seconds"] if args.extractor == "gemini" else time.perf_counter() - started)
        invented += len(unsupported_items(record, note))
        for field in FIELDS:
            predicted = [item.value for item in getattr(record, field)]
            items += len(predicted)
            expected = [item.value for item in getattr(answer, field)]
            result = count(predicted, expected)
            totals[field] = [t + r for t, r in zip(totals[field], result)]
            exact = [t + r for t, r in zip(exact, count(predicted, expected, _exact))]
    print(f"{args.split}: {len(paths)} notes, {args.extractor}" + (f" ({gemini.MODEL})" if args.extractor == "gemini" else ""))
    for field, result in totals.items():
        print(f"  {field:16} F1 {f1(*result):6.1%}   found {result[0]}, wrong {result[1]}, missed {result[2]}")
    overall = [sum(r[i] for r in totals.values()) for i in range(3)]
    print(f"  {'overall':16} F1 {f1(*overall):6.1%}   found {overall[0]}, wrong {overall[1]}, missed {overall[2]}")
    print(f"  {'overall exact':16} F1 {f1(*exact):6.1%}   found {exact[0]}, wrong {exact[1]}, missed {exact[2]}")
    print(f"  invented: {invented}/{items} items" + (f" (caught by the check and removed: {caught})" if args.extractor == "gemini" else ""))
    print(f"  time per note: average {sum(seconds) / len(seconds) * 1000:.0f} ms, slowest {max(seconds) * 1000:.0f} ms")


if __name__ == "__main__":
    main()
