"""
Stage 10: Validate
Checks generated text against evidence before packaging. This does not
block output - it annotates a validation report so risks stay visible
rather than silently hidden, matching the doc's "errors must not be hidden" rule.
"""
import re

SECRET_LEAK_HINTS = ["sk-", "AKIA", "-----BEGIN", "BEGIN PRIVATE"]


def validate_output(sections: dict, all_file_paths: set, detected_routes: set) -> dict:
    report = {"file_reference_issues": [], "secret_leak_warnings": [], "ok": True}

    file_pattern = re.compile(r"[\w\-/]+\.\w{1,5}")
    for name, text in sections.items():
        for match in file_pattern.findall(text):
            if match in all_file_paths:
                continue
            # only flag things that look like real repo-relative paths (contain a slash)
            if "/" in match and not match.startswith("http"):
                report["file_reference_issues"].append({"section": name, "referenced": match})

        for hint in SECRET_LEAK_HINTS:
            if hint in text:
                report["secret_leak_warnings"].append({"section": name, "hint": hint})
                report["ok"] = False

    return report
