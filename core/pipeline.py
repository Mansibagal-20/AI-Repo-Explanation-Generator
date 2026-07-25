"""
Orchestrates the full pipeline described in the assignment doc, Section 10.
Each stage is a separate module so failures are isolated and easy to debug.
"""
from . import extractor, tech_detector, important_files, relationships, secrets as secrets_mod
from . import tutorial_generator, diagrams, validator, packager

STAGE_LABELS = [
    "Extracting repository",
    "Reading files",
    "Detecting technologies",
    "Finding important components",
    "Mapping relationships",
    "Identifying the requested user flow",
    "Generating explanations",
    "Generating diagrams",
    "Preparing download package",
]


def run_pipeline(zip_bytes: bytes, workdir: str, product_description: str,
                  feature_to_trace: str, level: str, progress_cb=None):
    """
    level: one of "beginner", "product", "developer"
    progress_cb: callable(stage_label:str) invoked as each stage starts.
    Returns a dict with everything the UI needs to render results + the output ZIP bytes.
    """
    def report(stage):
        if progress_cb:
            progress_cb(stage)

    # Stage 1-2
    report(STAGE_LABELS[0])
    inventory = extractor.extract_repository(zip_bytes, workdir)
    report(STAGE_LABELS[1])
    file_dicts = inventory.as_dicts()
    file_paths = [f["path"] for f in file_dicts if f["included"]]

    # Stage 3
    report(STAGE_LABELS[2])
    tech = tech_detector.detect_technologies(inventory.root_dir, file_paths)

    # Stage 4
    report(STAGE_LABELS[3])
    important = important_files.identify_important_files(file_dicts, top_n=20)

    # Stage 5
    report(STAGE_LABELS[4])
    rels = relationships.extract_relationships(inventory.root_dir, file_paths)

    # Secret scan (part of stage 4/5 evidence gathering, used throughout).
    # Intentionally scans ALL files, not just the "included" subset, since
    # secret-bearing files (.env etc.) are often excluded from normal analysis.
    all_paths_for_secret_scan = [f["path"] for f in file_dicts]
    secret_findings = secrets_mod.scan_for_secrets(inventory.root_dir, all_paths_for_secret_scan)

    # Stage 6-7 setup
    report(STAGE_LABELS[5])
    evidence_text = tutorial_generator._condensed_inventory_text(
        file_dicts, tech, important, rels, secret_findings
    )
    context = {
        "evidence_text": evidence_text,
        "product_description": product_description,
        "feature_to_trace": feature_to_trace,
    }
    plan = tutorial_generator.build_explanation_plan(context)
    context["plan"] = plan

    # Stage 8
    report(STAGE_LABELS[6])
    personalization = tutorial_generator.PERSONALIZATION[level]
    sections = tutorial_generator.generate_all_sections(context, personalization, progress_cb=report)

    # Stage 9
    report(STAGE_LABELS[7])
    diagram_set = {
        "architecture": diagrams.architecture_diagram(tech),
        "repo_map": diagrams.repo_map_diagram(important),
        "user_flow_sequence": diagrams.user_flow_sequence_diagram(context),
    }

    # Stage 10
    all_paths = set(file_paths)
    detected_routes = {r["target"] for r in rels if r["relationship"] == "declares_route"}
    validation_report = validator.validate_output(sections, all_paths, detected_routes)

    # Stage 11
    report(STAGE_LABELS[8])
    output_zip_bytes = packager.build_output_zip(sections, diagram_set, tech, validation_report, secret_findings)

    return {
        "project_id": inventory.project_id,
        "root_dir": inventory.root_dir,
        "tech": tech,
        "important_files": important,
        "relationships": rels,
        "secret_findings": secret_findings,
        "plan": plan,
        "sections": sections,
        "diagrams": diagram_set,
        "validation_report": validation_report,
        "output_zip_bytes": output_zip_bytes,
    }
