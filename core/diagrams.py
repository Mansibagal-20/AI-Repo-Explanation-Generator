"""
Stage 9: Generate Diagrams (Mermaid definitions).
Architecture + repo map are built deterministically from structured data.
The user-flow sequence diagram is LLM-assisted since it requires reasoning
about which step follows which, but is constrained to the evidence given.
"""
from .llm_client import call_llm

EVIDENCE_RULES = (
    "Only reference files, routes, or components that appear in the evidence. "
    "Do not invent participants or steps."
)


def architecture_diagram(tech: dict) -> str:
    frameworks = list(tech.get("frameworks", {}).keys())
    frontend = next((f for f in frameworks if f in ("React", "Next.js", "Vue.js", "Angular", "Svelte", "Streamlit")), "Frontend")
    backend = next((f for f in frameworks if f in ("Express.js", "FastAPI", "Flask", "Django", "Spring Boot")), "Backend API")
    db = next((f for f in frameworks if "SQL" in f or "Mongo" in f or "Redis" in f or "ORM" in f), None)
    ai = next((f for f in frameworks if "API" in f and f not in (frontend, backend)), None)

    frontend = _mermaid_safe_label(frontend)
    backend = _mermaid_safe_label(backend)

    lines = ["flowchart TD", f'    User["User"] --> FE["{frontend}"]', f'    FE --> BE["{backend}"]']
    if db:
        # Cylinder shape syntax is DB[(label)] - the label itself must not
        # contain parentheses or it breaks the shape delimiters. Strip them
        # rather than just escaping quotes.
        db_label = _mermaid_safe_label(db).replace("(", "").replace(")", "")
        lines.append(f"    BE --> DB[({db_label})]")
    if ai:
        ai_label = _mermaid_safe_label(ai)
        lines.append(f'    BE --> AI["{ai_label}"]')
    if tech.get("has_docker"):
        lines.append("    subgraph Deployment")
        lines.append("        BE")
        if db:
            lines.append("        DB")
        lines.append("    end")
    return "\n".join(lines)


def _mermaid_safe_label(text: str) -> str:
    """
    Escapes characters that would otherwise break a quoted Mermaid node
    label (a literal '"' closes the label early, and newlines are
    invalid inside it), producing an unparsable diagram.
    """
    return text.replace('"', "#quot;").replace("\n", " ").replace("\r", "")


def repo_map_diagram(important_files: list) -> str:
    top_dirs = {}
    for f in important_files:
        parts = f["path"].split("/")
        top = parts[0] if len(parts) > 1 else "(root)"
        top_dirs.setdefault(top, []).append(f["path"])

    lines = ["flowchart TD", "    ROOT[Repository Root]"]
    for i, (folder, _files) in enumerate(top_dirs.items()):
        node_id = f"D{i}"
        label = _mermaid_safe_label(folder)
        lines.append(f'    ROOT --> {node_id}["{label}/"]')
    return "\n".join(lines)


def user_flow_sequence_diagram(context: dict) -> str:
    system = (
        "You generate a Mermaid sequenceDiagram tracing one user-selected feature through a "
        "codebase, using only the evidence provided. " + EVIDENCE_RULES +
        " Respond with ONLY the mermaid code (starting with 'sequenceDiagram'), no markdown fences, no explanation."
    )
    prompt = f"""
Repository evidence:
{context['evidence_text']}

Feature to trace: {context.get('feature_to_trace') or context.get('plan', {}).get('user_flow_to_trace', 'the main user action')}

Generate the sequence diagram now. Typical participants: User, Frontend, Backend, Service, Database,
External API - but only include the ones supported by evidence.
"""
    text = call_llm(system, prompt, max_output_tokens=800)
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("mermaid"):
            text = text[7:]
    if not text.lower().startswith("sequencediagram"):
        text = "sequenceDiagram\n    Note over User,Backend: Insufficient evidence to confidently trace this flow"
    return text.strip()


def _pako_encode(mermaid_code: str) -> str:
    """
    Deflate-compress + base64url-encode the diagram the way mermaid.ink's
    '/svg/pako:' endpoint expects (same scheme Mermaid Live Editor uses).

    Why: the old implementation base64-encoded the raw text and hit
    '/svg/{base64}'. That works for small diagrams but produces very long
    URLs for bigger ones (e.g. a Repository Map with many top-level
    folders) - long enough that the request silently fails to render.
    Compressing first keeps the URL short regardless of diagram size.
    """
    import base64
    import json
    import zlib

    state = {"code": mermaid_code, "mermaid": {"theme": "default"}}
    payload = json.dumps(state).encode("utf-8")
    compressed = zlib.compress(payload, level=9)
    return base64.urlsafe_b64encode(compressed).decode("ascii")


def mermaid_to_svg_url(mermaid_code: str) -> str:
    """Returns a mermaid.ink URL that renders the diagram as SVG (no local renderer needed)."""
    if not mermaid_code or not mermaid_code.strip():
        raise ValueError("Cannot build a diagram URL from empty Mermaid code")
    encoded = _pako_encode(mermaid_code)
    return f"https://mermaid.ink/svg/pako:{encoded}"


def render_mermaid(mermaid_code: str, timeout: float = 8.0) -> dict:
    """
    Builds the mermaid.ink URL AND validates that it actually renders,
    instead of trusting the URL blindly. This matters because mermaid.ink
    returns HTTP 200 even when the diagram is invalid - it just embeds an
    error message inside the SVG - so a naive st.image() call can silently
    show a broken/garbled image with no indication anything went wrong.

    Never raises. Always returns a dict the caller can branch on:
      {"ok": True,  "url": "https://mermaid.ink/svg/pako:..."}
      {"ok": False, "error": "<human readable reason>"}
    """
    import requests

    try:
        url = mermaid_to_svg_url(mermaid_code)
    except Exception as e:
        return {"ok": False, "error": f"Could not encode the diagram: {e}"}

    try:
        resp = requests.get(url, timeout=timeout)
    except requests.RequestException as e:
        return {"ok": False, "error": f"Could not reach the diagram renderer: {e}"}

    if resp.status_code != 200:
        return {"ok": False, "error": f"Diagram renderer returned HTTP {resp.status_code} for {url}"}

    body = resp.content
    if not body or not body.lstrip().startswith(b"<svg"):
        return {"ok": False, "error": "Diagram renderer did not return a valid image"}

    # mermaid.ink renders parse errors *into* the SVG rather than failing
    # the HTTP request, so a 200 + <svg> isn't proof the diagram is right.
    lowered = body.lower()
    if b"syntax error" in lowered or b"parse error" in lowered or b"mermaid version" in lowered and b"error" in lowered:
        return {"ok": False, "error": "The renderer reported a syntax error in the diagram"}

    return {"ok": True, "url": url}