"""Score core/tech_detector.py against labels.csv. No LLM calls.

  python score.py --clone   download the 5 test repos into evals/repos (not committed)
  python score.py --check   validate the setup; prints no detector results
  python score.py           score (refuses until every row is approved yes/no)

Each repo is scored twice: "app" passes only the files the pipeline includes,
"detector" passes every file the extractor found.
"""
import csv
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core import extractor, tech_detector  # noqa: E402

# Pinned so the labels and the code they describe cannot drift apart.
COMMITS = {
    "StudentRegistrar": "79dc96a6c8d956c068b4b6f207016bf8314d9fa4",
    "placement-management-system": "ec7a8dc8823b117bf1c7b7fb461b93b6f623df7d",
    "healthcare-readmission-dashboard": "9150a54d0c07db40cda7942fc48a9a418b64756d",
    "Real-Time-Reddit-Analytics": "5ff377ecea4afe6766f29e57ab814f93aa040c29",
    "Buss_pass_generation_system-": "91a6714d9aaf2a7b2c15e2b25dc2a4c2e0b92213",
}
PACKAGE_MANAGER_LABELS = {
    "npm/yarn (Node.js)", "pip (Python)", "Maven/Gradle (Java)",
    "Bundler (Ruby)", "Go modules", "Cargo (Rust)",
}
KNOWN_LABELS = set(tech_detector.FRAMEWORK_SIGNATURES.values()) | PACKAGE_MANAGER_LABELS | {"Docker"}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(HERE / "repos" / repo), *args],
                          check=True, capture_output=True).stdout


def clone_repos():
    for repo, commit in COMMITS.items():
        target = HERE / "repos" / repo
        if not target.exists():
            print(f"cloning {repo}")
            subprocess.run(["git", "clone", "-q", f"https://github.com/Mansibagal-20/{repo}", str(target)], check=True)
        git(repo, "checkout", "-q", commit)


def load_labels():
    with open(HERE / "labels.csv", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def detected_labels(tech):
    return set(tech["frameworks"]) | set(tech["package_managers"]) | ({"Docker"} if tech["has_docker"] else set())


def run_detector(zip_bytes):
    """Return (app result, detector-alone result)."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        inv = extractor.extract_repository(zip_bytes, work)
        files = inv.as_dicts()
        included = [f["path"] for f in files if f["included"]]  # same as pipeline.py
        everything = [f["path"] for f in files]
        return (tech_detector.detect_technologies(inv.root_dir, included),
                tech_detector.detect_technologies(inv.root_dir, everything))


def classify(row, app, alone):
    """Say whether the app found a correct technology and, if not, why."""
    label = row["detector_label"]
    if not label:
        return "no signature"
    if label in detected_labels(app):
        return "found"
    if label in detected_labels(alone):
        return "filtered out"
    if row["declared_in"] not in alone["manifests_found"]:
        return "manifest not recognised"
    return "keyword did not match"


def check(rows):
    problems = []
    for repo, commit in COMMITS.items():
        if git(repo, "rev-parse", "HEAD").decode().strip() != commit:
            problems.append(f"{repo}: not at the pinned commit")
    seen = set()
    for r in rows:
        where = f"{r['repo']} / {r['technology']}"
        if r["repo"] not in COMMITS:
            problems.append(f"{where}: unknown repo")
            continue
        if r["detector_label"] and r["detector_label"] not in KNOWN_LABELS:
            problems.append(f"{where}: detector has no label {r['detector_label']!r}")
        for key in {("tech", r["technology"]), ("label", r["detector_label"])}:
            if key[1] and (r["repo"], *key) in seen:
                problems.append(f"{where}: duplicate {key[0]}")
            seen.add((r["repo"], *key))
        try:
            text = git(r["repo"], "show", f"HEAD:{r['declared_in']}").decode("utf-8", "replace")
        except subprocess.CalledProcessError:
            problems.append(f"{where}: {r['declared_in']} does not exist")
            continue
        if r["declared_as"] not in text:
            problems.append(f"{where}: {r['declared_as']!r} is not in {r['declared_in']}")
        if r["approved"].strip().lower() not in ("", "yes", "no"):
            problems.append(f"{where}: approved must be yes, no or blank")
    return problems


def pct(n, d):
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a (0 cases)"


def report(rows, results):
    """rows: approved labels. results: {repo: (app, alone)}."""
    outcomes = Counter()
    per_tech = defaultdict(lambda: {m: Counter() for m in ("app", "detector")})
    totals = {m: Counter() for m in ("app", "detector")}
    for repo, (app, alone) in results.items():
        mine = [r for r in rows if r["repo"] == repo]
        expected = {r["detector_label"] for r in mine if r["detector_label"]}
        print(f"\n== {repo}")
        for r in mine:
            outcome = classify(r, app, alone)
            outcomes[outcome] += 1
            print(f"  {r['technology']:24} {outcome}")
        for mode, tech in (("app", app), ("detector", alone)):
            got = detected_labels(tech)
            for kind, labels in (("tp", got & expected), ("fp", got - expected), ("fn", expected - got)):
                totals[mode][kind] += len(labels)
                for label in labels:
                    per_tech[label][mode][kind] += 1
            for label in sorted(got - expected):
                print(f"  WRONG ({mode}): {label} from {tech['frameworks'].get(label, 'filename')}")

    print("\n== Overall")
    for mode, t in totals.items():
        print(f"  {mode:9} precision {pct(t['tp'], t['tp'] + t['fp'])}"
              f" | recall, technologies it has a label for {pct(t['tp'], t['tp'] + t['fn'])}"
              f" | recall, all technologies {pct(t['tp'], len(rows))}")
    print("\n== What happened to each correct technology in the app")
    for outcome, n in outcomes.most_common():
        print(f"  {outcome:24} {n}")
    print("\n== Per technology (right / wrong / missed)")
    for label in sorted(per_tech):
        cells = [f"{m} {c['tp']}/{c['fp']}/{c['fn']}" for m, c in per_tech[label].items()]
        print(f"  {label:28} " + "   ".join(cells))
    return totals, outcomes


def main():
    if "--clone" in sys.argv[1:]:
        clone_repos()
        return
    missing = [repo for repo in COMMITS if not (HERE / "repos" / repo).is_dir()]
    if missing:
        sys.exit(f"Missing test repos: {', '.join(missing)}. Run: python evals/score.py --clone")
    rows = load_labels()
    problems = check(rows)
    if problems:
        sys.exit("Problems found:\n  " + "\n  ".join(problems))
    unreviewed = [r for r in rows if not r["approved"].strip()]
    checking = "--check" in sys.argv[1:]
    if unreviewed and not checking:
        sys.exit(f"Not scoring: {len(unreviewed)} of {len(rows)} labels are not reviewed. "
                 "Fill in the approved column of labels.csv with yes or no.")
    results = {repo: run_detector(git(repo, "archive", "--format=zip", f"--prefix={repo}/", "HEAD"))
               for repo in COMMITS}
    if checking:
        print(f"OK: {len(rows)} labels, {len(unreviewed)} not reviewed, detector ran on {len(results)} repos")
        return
    report([r for r in rows if r["approved"].strip().lower() == "yes"], results)


if __name__ == "__main__":
    main()
