"""
Stage 6: Generate File Summaries
Stage 7: Build Explanation Plan
Stage 8: Generate Tutorials (one section at a time, never the whole repo at once)
Section 11: Personalization Logic
Section 12: Evidence and Confidence Rules
"""
from .llm_client import call_llm
from .secrets import redact

PERSONALIZATION = {
    "beginner": {
        "level": "beginner",
        "tone": "simple and friendly",
        "use_analogies": True,
        "explain_jargon": True,
        "include_code_details": "limited",
        "explain_step_by_step": True,
        "instruction": (
            "Write for someone with little to no programming knowledge. Use simple language, "
            "everyday analogies, and explain every technical term the first time it appears. "
            "Avoid unexplained jargon. Be step-by-step."
        ),
    },
    "product": {
        "level": "product/semi-technical",
        "tone": "product-oriented, moderate technical terminology",
        "use_analogies": True,
        "explain_jargon": True,
        "include_code_details": "moderate",
        "explain_step_by_step": True,
        "instruction": (
            "Write for someone who understands products, workflows and APIs at a basic level. "
            "Focus on how components support business capabilities. Use moderate technical terms, "
            "define anything unusual."
        ),
    },
    "developer": {
        "level": "developer",
        "tone": "technical, precise",
        "use_analogies": False,
        "explain_jargon": False,
        "include_code_details": "high",
        "explain_step_by_step": True,
        "instruction": (
            "Write for a software developer. Use precise technical language, reference files, "
            "classes and functions directly. Minimal introductory explanation, more implementation detail."
        ),
    },
}

EVIDENCE_RULES = (
    "Every non-trivial claim must be labelled with a confidence level: Confirmed, Inferred, "
    "Unclear, or Missing. 'Confirmed' means directly supported by code you were shown. "
    "'Inferred' means strongly suggested but not fully confirmed. Never present inference as "
    "confirmed fact. Never invent files, routes, or steps that were not provided as evidence. "
    "If something cannot be determined, say so explicitly rather than guessing."
)


def _condensed_inventory_text(inventory: dict, tech: dict, important_files: list, relationships: list, secrets: list) -> str:
    lines = []
    lines.append(f"LANGUAGES DETECTED (by file count): {tech['languages']}")
    lines.append(f"FRAMEWORKS/LIBRARIES DETECTED: {tech['frameworks']}")
    lines.append(f"PACKAGE MANAGERS: {tech['package_managers']}")
    lines.append(f"DOCKER PRESENT: {tech['has_docker']}")
    lines.append(f"MANIFEST FILES FOUND: {tech['manifests_found']}")
    lines.append("\nIMPORTANT FILES (path, size, category):")
    for f in important_files:
        lines.append(f"  - {f['path']} | {f.get('size', 0)} bytes | {f.get('category', 'other')}")
    lines.append(f"\nTOTAL FILES IN REPO: {len(inventory)}")
    lines.append("\nRELATIONSHIPS DETECTED (source -> relationship -> target):")
    for r in relationships[:80]:
        lines.append(f"  - {r['source']} --{r['relationship']}--> {r['target']}  (evidence: {r['evidence']})")
    if secrets:
        lines.append("\nPOTENTIAL SECRETS DETECTED (do not reproduce values, only acknowledge):")
        for s in secrets:
            lines.append(f"  - {s['file']}: {s['type']}")
    return "\n".join(lines)


def build_explanation_plan(context: dict) -> dict:
    """Stage 7: ask the LLM to plan before generating tutorials."""
    system = (
        "You are a senior engineer creating a plan for explaining an unfamiliar codebase to "
        "someone else. You will be given deterministic evidence extracted from the repository. "
        + EVIDENCE_RULES + " Respond ONLY with valid JSON, no markdown fences, no preamble."
    )
    prompt = f"""
Repository evidence:
{context['evidence_text']}

User-provided product description (optional, may be empty): {context.get('product_description', '(none provided)')}
User-requested feature to trace (optional, may be empty): {context.get('feature_to_trace', '(none provided)')}

Return a JSON object with this exact shape:
{{
  "major_modules": ["..."],
  "explanation_order": ["..."],
  "user_flow_to_trace": "the single most important flow to trace end-to-end",
  "required_diagrams": ["architecture", "user_flow_sequence", "repo_map"],
  "concepts_needing_analogies": ["..."],
  "areas_of_uncertainty": ["..."]
}}
"""
    return call_llm(system, prompt, expect_json=True)


def generate_section(section_name: str, context: dict, personalization: dict) -> str:
    """Stage 8: generate ONE section at a time."""
    system = (
        f"You are writing one section of a generated codebase tutorial called '{section_name}'. "
        f"Audience level: {personalization['level']}. Tone: {personalization['tone']}. "
        f"{personalization['instruction']} {EVIDENCE_RULES} "
        "Only use the evidence provided below - do not invent files, routes, or behavior. "
        "Write in clean Markdown with headers and bullet points where useful."
    )
    prompt = f"""
Repository evidence:
{context['evidence_text']}

Explanation plan:
{context.get('plan', '(no plan available)')}

User-provided product description: {context.get('product_description', '(none provided)')}
User-requested feature to trace: {context.get('feature_to_trace', '(none provided)')}

Write the "{section_name}" section now. Be concrete and reference specific file paths from the
evidence wherever possible. If evidence is insufficient for part of this section, explicitly say:
"The repository does not provide enough information to confirm this." rather than guessing.
"""
    text = call_llm(system, prompt, max_output_tokens=2200)
    return redact(text)


SECTION_ORDER = [
    "Start Here",
    "Product Overview",
    "Technology Stack",
    "Architecture Explanation",
    "Important Component Guide",
    "Main User Flow",
    "Repository Guide",
    "How to Run the Product",
    "Unknowns and Risks",
]


def generate_all_sections(context: dict, personalization: dict, progress_cb=None) -> dict:
    """Runs Stage 6-8 end to end. progress_cb(stage_label) is called before each section."""
    sections = {}
    for name in SECTION_ORDER:
        if progress_cb:
            progress_cb(f"Generating: {name}")
        sections[name] = generate_section(name, context, personalization)
    return sections
