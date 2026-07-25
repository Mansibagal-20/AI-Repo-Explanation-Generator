"""
Stage 11: Package
Bundles all generated markdown + diagrams + metadata into a downloadable ZIP.
"""
import io
import json
import zipfile

SECTION_FILENAMES = {
    "Start Here": "00_start_here.md",
    "Product Overview": "01_product_overview.md",
    "Technology Stack": "02_technology_stack.md",
    "Architecture Explanation": "03_architecture.md",
    "Important Component Guide": "04_components.md",
    "Main User Flow": "05_main_user_flow.md",
    "Repository Guide": "06_repository_guide.md",
    "How to Run the Product": "07_how_to_run.md",
    "Unknowns and Risks": "08_unknowns_and_risks.md",
}


def build_output_zip(sections: dict, diagrams: dict, tech: dict, validation_report: dict, secret_findings: list) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, text in sections.items():
            filename = SECTION_FILENAMES.get(name, f"{name.lower().replace(' ', '_')}.md")
            zf.writestr(filename, f"# {name}\n\n{text}\n")

        for diagram_name, mermaid_code in diagrams.items():
            zf.writestr(f"diagrams/{diagram_name}.mmd", mermaid_code)

        zf.writestr("metadata/technology_summary.json", json.dumps(tech, indent=2, default=list))
        zf.writestr("metadata/validation_report.json", json.dumps(validation_report, indent=2))
        zf.writestr("metadata/secret_findings.json", json.dumps(secret_findings, indent=2))

    return buf.getvalue()
