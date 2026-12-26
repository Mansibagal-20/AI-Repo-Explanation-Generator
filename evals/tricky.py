"""Run each case in tricky_names.json through the app's extractor and detector, one made-up repo per case.

Kept apart from score.py: these cases are chosen to be hard, so they must not be mixed into the real-repo score.
Only technology names are compared; package managers and Docker come from file names alone.
"""
import io
import json
import zipfile

import score


def run_case(case):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("repo/" + case["file"], case["text"])
    app, _ = score.run_detector(buf.getvalue())
    return set(app["frameworks"])


def main():
    cases = json.loads((score.HERE / "tricky_names.json").read_text(encoding="utf-8"))
    group, failed, wrong, missed = None, 0, 0, 0
    for c in cases:
        if c["group"] != group:
            group = c["group"]
            print(f"\n== {group}")
        got, correct = run_case(c), set(c["correct"])
        extra, lost = sorted(got - correct), sorted(correct - got)
        failed, wrong, missed = failed + bool(extra or lost), wrong + len(extra), missed + len(lost)
        result = "; ".join([f"WRONG: {x}" for x in extra] + [f"MISSED: {x}" for x in lost]) or "ok"
        print(f"  {c['name']:28} {c['file']:17} {result:32} {c['why']}")
    print(f"\n{len(cases) - failed}/{len(cases)} cases right | wrong detections {wrong} | missed {missed}")


if __name__ == "__main__":
    main()
