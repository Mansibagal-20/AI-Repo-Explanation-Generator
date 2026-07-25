# AI Repository Explanation Generator — V0

A Streamlit application that takes a software repository (as a ZIP file)
and produces a personalized, visual, plain-language explanation of how the
codebase works — tailored to Beginner, Product/Semi-Technical, or Developer
audiences.

Built against the **V0 Build Task: AI Repository Explanation Generator**
brief. Every section below maps directly to a numbered section of that
brief so it's easy to verify coverage.

---

## 1. Objective (Brief §1)

Help a non-technical or semi-technical product builder understand an
unfamiliar repository: what it does, what it's built with, how it's
structured, how its parts communicate, which files matter, and how one
important user action flows through the whole system — without assuming
the reader already knows how to code.

This is a V0: the goal is a working, demonstrable proof of that value, not
a production-grade code-intelligence platform.

## 2. Why Streamlit (Brief §9 — stack is free to choose)

The brief explicitly leaves the stack open. A single Streamlit app delivers
a real, working, demoable product — wizard flow, staged progress, tabbed
results, upload/download — without splitting time across a separate
frontend and backend. Given the ~5-6 day build window, that trade-off
buys back time for the part that's actually hard: the analysis pipeline
and prompt quality, rather than UI plumbing.

## 3. Architecture Summary (Brief §19.3)

```
                 ┌─────────────────────────┐
                 │   Streamlit UI (app.py)  │
                 │   5-step wizard          │
                 └────────────┬─────────────┘
                              │
                 ┌────────────▼─────────────┐
                 │   core/pipeline.py        │
                 │   orchestrates stages 1-11│
                 └────────────┬─────────────┘
      ┌───────────────────────┼───────────────────────────┐
      │                       │                            │
┌─────▼──────┐        ┌───────▼────────┐          ┌────────▼────────┐
│ Deterministic│        │  LLM-assisted   │          │  Output          │
│ analysis     │        │  generation     │          │  assembly        │
│              │        │  (Groq)         │          │                  │
│ extractor.py │        │ tutorial_       │          │ validator.py     │
│ tech_        │        │ generator.py    │          │ packager.py      │
│  detector.py │        │ diagrams.py     │          │                  │
│ important_   │        │ (user-flow      │          │                  │
│  files.py    │        │  sequence only) │          │                  │
│ relationships│        │                 │          │                  │
│  .py         │        │                 │          │                  │
│ secrets.py   │        │                 │          │                  │
└──────────────┘        └────────┬────────┘          └──────────────────┘
                                  │
                          ┌───────▼────────┐
                          │  Groq API       │
                          │ llama-3.1-8b-   │
                          │ instant         │
                          └─────────────────┘
```

**Design principle (Brief §9):** every stage that *can* be deterministic
is deterministic — file inventory, tech detection from manifest files,
import/route extraction via regex, and secret scanning never touch the
LLM. The LLM is reserved for what genuinely requires reasoning: the
explanation plan, each of the 9 tutorial sections (generated **one at a
time**, never the whole repo in a single prompt — per Brief §9's "do not
send the complete repository in one prompt"), and the user-flow sequence
diagram. This keeps output grounded in real evidence instead of the model
inventing structure.

`pipeline.py` is the single orchestrator — it calls every stage module in
order (extractor → tech_detector → important_files → relationships →
secrets → tutorial_generator → diagrams → validator → packager) and
returns one dict with everything the UI needs, including the final ZIP
bytes. One notable detail: the secret scan deliberately runs over **every**
inventoried file, not just the ones marked `included` for LLM analysis —
because secret-bearing files like `.env` are often intentionally excluded
from the "important files" set, but still need to be checked.

## 4. Folder Structure

```
repo_explainer/
├── app.py                       # Streamlit UI — the 5-step wizard (Brief §4)
├── requirements.txt
├── .env.example                  # copy to .env and add your key
├── core/
│   ├── extractor.py              # Stage 1-2: unzip, build file inventory
│   ├── tech_detector.py          # Stage 3: parse package.json/requirements.txt/etc
│   ├── important_files.py        # Stage 4: heuristic scoring of important files
│   ├── relationships.py          # Stage 5: regex-based import/route/API extraction
│   ├── secrets.py                 # Stage 13: detect + mask secret-like values
│   ├── llm_client.py              # Thin wrapper around Groq (retries on rate limits)
│   ├── tutorial_generator.py      # Stage 6-8: file summaries, plan, tutorials
│   ├── diagrams.py                 # Stage 9: Mermaid diagram generation + rendering
│   ├── validator.py                # Stage 10: sanity-checks output vs. evidence
│   ├── packager.py                  # Stage 11: builds the downloadable ZIP
│   └── pipeline.py                   # Orchestrates all stages in order
└── tests/                              # (add scan outputs here per §22/§23)
```

## 5. Setup

1. **Python 3.10+** required.
2. **Create a virtual environment** (recommended):
   ```
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```
3. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```
4. **Get a free Groq API key:** go to https://console.groq.com/keys, sign
   in, and create a key. The free tier is sufficient for this assignment.
5. **Configure your key:**
   ```
   cp .env.example .env
   ```
   Then open `.env` and paste your key:
   ```
   GROQ_API_KEY=your_actual_key_here
   ```

## 6. Run the App

```
streamlit run app.py
```

Opens at `http://localhost:8501`. Upload a ZIP of any repository to try it.

## 7. User Journey (Brief §2, §4)

| Step | What happens | Where |
|---|---|---|
| 1. Upload | User uploads a repository ZIP; format is validated | `app.py` Step 1, `extractor.py` |
| 2. Product context *(optional)* | User optionally describes the product and names a feature to trace | `app.py` Step 2 |
| 3. Technical level | User picks Beginner / Product / Developer | `app.py` Step 3 |
| 4. Scan | Repository is extracted, inventoried, and analyzed with staged progress | `app.py` Step 4, `pipeline.py` |
| 5. Results | Explanation shown in separated tabs, not one long block of text | `app.py` Step 5 |
| 6. Download | Full package downloadable as ZIP | `packager.py` |

The nine scan progress stages shown to the user (Brief §4, Step 4) map
1:1 onto `pipeline.py`'s internal stages: extracting → reading files →
detecting technologies → finding important components → mapping
relationships → identifying the requested user flow → generating
explanations → generating diagrams → preparing the download package.

## 8. Repository Extraction & Inventory (Brief §4 Step 1, Stages 1-2)

Implemented in `extractor.py`:

- **Validation**: rejects non-ZIP uploads with a clear `ValueError`
  ("The uploaded file is not a valid ZIP archive"), and guards against
  zip bombs by refusing to extract if uncompressed content would exceed
  500MB.
- **Root detection**: if the ZIP extracts to a single top-level folder
  (the common case — e.g. GitHub's "Download ZIP" wraps everything in
  `reponame-main/`), the extractor descends into it automatically so
  paths in the rest of the pipeline are clean.
- **Folder exclusion**: `.git`, `node_modules`, `__pycache__`, `.venv`,
  `venv`, `dist`, `build`, `.next`, `.nuxt`, `coverage`, `.pytest_cache`,
  `.idea`, `.vscode`, `target`, `vendor`, `.mypy_cache`, `.tox`,
  `egg-info`, `.cache`, and any dotfile-style directory are skipped
  during the walk.
- **File inventory**: every remaining file gets a record with path,
  extension, detected language (15 languages mapped, e.g. `.py` →
  Python, `.tsx` → TypeScript (TSX)), size, a heuristic category
  (`backend_route`, `data_model`, `frontend_component`, `authentication`,
  `ai_prompt`, `ai_agent`, etc., guessed from filename keywords), and an
  `included` flag. `included` is true for recognized code/config
  extensions, any `.env*` file, and `Dockerfile`/`Makefile`/`README`
  regardless of extension — everything else is inventoried but excluded
  from downstream LLM analysis.
- If extraction produces zero readable files, the pipeline fails with a
  clear error rather than proceeding on empty data.

## 9. Technology Detection (Brief §5.3, Stage 3)

Implemented in `tech_detector.py` — purely deterministic manifest parsing,
no LLM call.

- **Manifests read**: `package.json`, `requirements.txt`, `pyproject.toml`,
  `pom.xml`, `build.gradle`, `Dockerfile`, `docker-compose.yml/.yaml`,
  `Gemfile`, `go.mod`, `Cargo.toml` (first 50KB of each).
- **Language counts**: every inventoried file's extension is tallied
  (e.g. `{"​.py": 42, ".ts": 18}`) to give a rough language breakdown.
- **Framework/library detection**: each manifest's raw text is
  substring-matched (case-insensitive) against 27 known signatures — see
  the full table in §17 below. `package.json` additionally gets its
  `dependencies`/`devDependencies` parsed as JSON and matched by exact
  dependency name, which is more precise than the raw-text substring pass
  used for other manifest types.
- **Package managers**: inferred from which manifest files are present
  (npm/yarn from `package.json`, pip from `requirements.txt`/
  `pyproject.toml`, Maven/Gradle from `pom.xml`/`build.gradle`, Bundler
  from `Gemfile`, Go modules from `go.mod`, Cargo from `Cargo.toml`).
- **Docker detection**: `has_docker` is set if any manifest filename
  contains "docker" (covers `Dockerfile` and both compose file spellings).
- Output feeds directly into the architecture diagram (`diagrams.py`) and
  the Technology Stack tutorial section.

## 10. Relationship Mapping (Brief §5, Stage 5)

Implemented in `relationships.py` — regex-based, scans only `.py`, `.js`,
`.jsx`, `.ts`, `.tsx` files, up to 200KB per file. Produces
`{source, relationship, target, evidence}` records for three relationship
types:

- **`imports`** — ES module imports, CommonJS `require()`, and both
  Python import forms (`from x import y` / `import x`).
- **`declares_route`** — Express/FastAPI/Flask-style route declarations,
  matched as `app.get(...)`/`router.post(...)` and decorator-style
  `@app.get(...)`, capturing HTTP method + path.
- **`calls_api`** — outbound HTTP calls via `axios.<method>()`,
  `fetch()`, or Python `requests.<method>()`.

Every relationship carries an `evidence` field: the actual matched source
line (truncated to 160 characters), so generated explanations can cite
real code rather than paraphrasing from memory. This is what powers the
frontend→backend call-tracing shown in the Main User Flow section and
sequence diagram.

## 11. Important File Selection (Brief §4 Step 4, Stage 4)

Implemented in `important_files.py` as a pure heuristic scorer — no LLM
call:

- `+5` if the filename is a recognized entry point (`main.py`, `app.py`,
  `index.js`, `server.ts`, `manage.py`, `wsgi.py`, `__init__.py`, etc.)
- `+3` if the path contains a high-value keyword (route, controller,
  service, model, schema, page, component, api, auth, prompt, agent,
  config, settings, readme, dockerfile, docker-compose)
- `-4` if the path is under a test/mock/fixture/docs-style directory
- `-1` per directory-depth level beyond 3 (mild penalty for very deeply
  nested files)
- `+1` if the file is small-but-non-trivial (between 0 and 20KB)
- `-2` if the file is empty
- Only files already marked `included` by the extractor are considered.
  The top 20 scoring files are passed forward; if every file scores ≤0
  (e.g. a very unusual repo layout), it falls back to the top 20 by raw
  score anyway rather than returning nothing.

## 12. Explanation Plan & Tutorial Generation (Brief §7-8, §11-12)

Implemented in `tutorial_generator.py`.

**Evidence condensation**: before any LLM call, all deterministic
findings — language/framework counts, the 20 important files, up to 80
relationship records, and secret findings (label only, never values) —
are flattened into a single plain-text evidence block. This is what gets
sent to the model instead of raw source files.

**Stage 7 — plan**: one LLM call asks for a JSON plan (major modules,
explanation order, the single most important flow to trace, which
diagrams are needed, concepts that need analogies, and known areas of
uncertainty) before any prose is generated.

**Stage 8 — sections, one call each**: the plan feeds into 9 separate LLM
calls, one per section, in a fixed order: Start Here → Product Overview →
Technology Stack → Architecture Explanation → Important Component Guide →
Main User Flow → Repository Guide → How to Run the Product → Unknowns and
Risks. Every section's output is passed through `secrets.redact()` before
being returned, as a second redaction pass beyond the one already applied
during evidence condensation.

**Personalization (Brief §11)** — the exact three configs used, keyed by
level:

| | Beginner | Product/Semi-Technical | Developer |
|---|---|---|---|
| Tone | Simple and friendly | Product-oriented, moderate terminology | Technical, precise |
| Analogies | Yes | Yes | No |
| Explains jargon | Yes | Yes | No |
| Code detail | Limited | Moderate | High |
| Step-by-step | Yes | Yes | Yes |

**Evidence rule (Brief §12)**, applied verbatim in every section's system
prompt: every non-trivial claim must be labelled Confirmed, Inferred,
Unclear, or Missing; inference is never presented as confirmed fact; the
model is instructed never to invent files, routes, or steps not present
in the evidence, and to say so explicitly when evidence is insufficient.

## 13. Mandatory Output Sections (Brief §5)

The results view is split into the sections required by the brief, so the
user is never faced with one long undifferentiated block of text:

Start Here · Product Overview · Technology Stack · Architecture ·
Important Components · Main User Flow · Repository Guide · How to Run ·
Unknowns and Risks · Diagrams

## 14. Visual Outputs (Brief §6)

Generated via Mermaid, rendered through the public mermaid.ink service:

- **System Architecture Diagram** — User → Frontend → Backend → Database /
  External services / AI component, where present.
- **Main User-Flow Diagram** — sequence diagram for the feature the user
  asked to have traced.
- **Repository Map** — major folders and their responsibilities (not
  every file).

`render_mermaid()` in `diagrams.py` doesn't just build the diagram URL —
it validates the response, since mermaid.ink can return HTTP 200 with an
error message embedded *inside* the SVG for an invalid diagram. On any
failure the raw Mermaid source is shown instead, with a link to paste it
into mermaid.live, so a broken diagram never fails silently.

## 15. Validation (Brief §10, §5.9)

Implemented in `validator.py`. Runs after all sections are generated and
**never blocks output** — it annotates a report so risks stay visible
rather than silently hidden, per the brief's "errors must not be hidden"
principle. Two checks:

- **File reference check**: scans generated section text for anything
  path-shaped (`word/word-word.ext`) and flags any that don't match a
  real file from the inventory and don't look like a URL — a lightweight
  guard against the model citing files that don't exist.
- **Secret leak check**: a coarse substring scan for four telltale
  fragments (`sk-`, `AKIA`, `-----BEGIN`, `BEGIN PRIVATE`) in the
  generated text itself. If any hit, `validation_report["ok"]` is set to
  `False` and the app surfaces a warning telling the user to review
  `metadata/validation_report.json` before sharing the output.

Note: this is a narrower, simpler check than the 7-pattern regex scan in
`secrets.py` — it's a last-line safety net on the model's *output*, not a
replacement for the repository-wide scan. See §18 for the limitation this
implies.

## 16. LLM Model and Rate Limits

`llm_client.py` calls Groq's `llama-3.1-8b-instant` model. A full repo
scan makes 9-11 separate LLM calls (per Brief §9's "generate each tutorial
separately" and §8), which adds up quickly against Groq's free-tier daily
token cap — the 8b model was chosen over the 70b variant specifically for
its larger daily allowance. If Groq returns a rate-limit (429) error,
`llm_client.py` automatically waits and retries once for short cooldowns
(≤20 seconds); longer cooldowns (e.g. the daily cap has been hit) surface
as a clear `RuntimeError` message rather than hanging the app.

## 17. Supported Technologies (Brief §19.8)

The full, authoritative signature list from `tech_detector.py:
FRAMEWORK_SIGNATURES` (27 entries, matched against manifest file
contents and, for `package.json`, exact dependency names):

| Category | Detected |
|---|---|
| Frontend frameworks | React, Next.js, Vue.js, Angular, Svelte |
| Backend frameworks | Express.js, FastAPI, Flask, Django, Spring Boot |
| App framework | Streamlit |
| HTTP client | Axios |
| ORMs / ODMs | Mongoose (MongoDB), Sequelize (SQL), SQLAlchemy (SQL), Prisma |
| AI / LLM APIs | OpenAI API, Google Gemini API, Anthropic API, LangChain |
| Database clients | PostgreSQL client (`pg`, `psycopg2`), MySQL client, MongoDB client (`pymongo`), Redis |
| Auth | JWT auth (`jsonwebtoken`), Passport.js, bcrypt |
| Testing | Jest, pytest, Mocha |

**Manifest files parsed**: `package.json`, `requirements.txt`,
`pyproject.toml`, `pom.xml`, `build.gradle`, `Dockerfile`,
`docker-compose.yml`/`.yaml`, `Gemfile`, `go.mod`, `Cargo.toml`.

**Package managers inferred**: npm/yarn (Node.js), pip (Python),
Maven/Gradle (Java), Bundler (Ruby), Go modules, Cargo (Rust).

**Languages**: any of the 15 extensions mapped in `extractor.py`
(Python, JavaScript, JSX, TypeScript, TSX, Java, Go, Ruby, PHP, Rust, C,
C++, C#, HTML, CSS, SCSS, SQL, JSON, YAML, Markdown, Shell) are counted
per-file for the language breakdown, independent of the framework
signature list above.

## 18. Secret Handling (Brief §13)

Implemented in `secrets.py`. Every file with a code/config-like extension
(`.py`, `.js`, `.ts`, `.jsx`, `.tsx`, `.json`, `.yml`, `.yaml`, `.env`, or
no extension) or a recognized env filename is read — up to the first
200KB — and checked against seven regex patterns:

| Pattern | Detects |
|---|---|
| OpenAI API key | `sk-` followed by 20+ alphanumeric characters |
| Generic AWS key | `AKIA` + 16 uppercase/digit characters |
| Google API key | `AIza` + 35 URL-safe characters |
| Private key block | `-----BEGIN [RSA/EC ]PRIVATE KEY-----` |
| Generic bearer token | `Bearer <20+ char token>` |
| Database URL with credentials | `postgres/mysql/mongodb://user:pass@...` |
| Env-style secret assignment | `API_KEY=`, `SECRET_KEY=`, `ACCESS_TOKEN=`, `PASSWORD=`, `DATABASE_URL=`, or `PRIVATE_KEY=` followed by a 6+ character value |

`pipeline.py` deliberately passes **every** inventoried file to this scan
(not just the `included` subset used for LLM analysis — see §3), since
`.env`-style files that legitimately hold secrets are often excluded from
normal analysis but still need checking.

On a match, the finding records only the **file path and pattern label**
(e.g. "A value matching the pattern for 'OpenAI API key' was detected")
— the actual matched value is never stored or surfaced. A separate
`redact()` pass applies the same seven patterns to any text before it's
written to generated output (called on every LLM section's output in
`tutorial_generator.py`), as a belt-and-braces safeguard in case a
secret-shaped string ends up quoted inside an LLM-generated explanation.

## 19. Evidence and Confidence Rules (Brief §12)

Every important claim in the generated tutorials is expected to state
whether it is:

- **Confirmed** — directly supported by code or configuration
- **Inferred** — strongly suggested but not fully confirmed
- **Unclear** — insufficient evidence
- **Missing** — a referenced/expected component could not be found

This rule is carried in the LLM system prompt (`tutorial_generator.py`,
§12 above), not enforced in code — `validator.py` checks file references
and gross secret leaks, but does not check whether confidence labels were
actually applied. Spot-check generated output against real repos during
testing rather than assuming this is guaranteed.

## 20. Output Package Contents (Brief §5, Stage 11)

Implemented in `packager.py`. The downloadable ZIP contains:

```
00_start_here.md
01_product_overview.md
02_technology_stack.md
03_architecture.md
04_components.md
05_main_user_flow.md
06_repository_guide.md
07_how_to_run.md
08_unknowns_and_risks.md
diagrams/
  <diagram_name>.mmd          # raw Mermaid source for every generated diagram
metadata/
  technology_summary.json     # structured tech-detection output (§9)
  validation_report.json      # §15 validation results
  secret_findings.json        # file + pattern-label only, never values (§18)
```

Each markdown section file is generated with a top-level heading matching
its section name, so the ZIP is readable standalone even outside the app.

## 21. Testing (Brief §17)

Test with at least two repositories:

1. **A standard web app** — frontend + backend + database + auth, ideally
   with Docker config.
2. **An AI-enabled app** — prompt templates, LLM API calls, and some
   RAG/agent logic.

For each: run the full wizard, download the output ZIP, and confirm the
two runs produce meaningfully different — not templated — output.

## 22. Known Limitations (V0)

- Relationship extraction (`relationships.py`) uses regex, not a real AST
  parser — it will miss dynamic imports, aliased routes, and non-JS/Python
  languages. Route detection is also limited to Express/FastAPI/Flask-style
  syntax (`app.get(...)`, `@app.get(...)`) — other frameworks' routing
  conventions (e.g. Django's `urls.py`, Spring's annotations) won't be
  picked up.
- Technology detection outside `package.json` is raw substring matching
  against manifest text, not a real parser — a false positive is possible
  if a signature string happens to appear in a comment or an unrelated
  context within a manifest file.
- Validation's secret-leak check (`validator.py`) is a coarse 4-pattern
  substring scan of the model's *output text*, materially weaker than the
  7-pattern regex scan `secrets.py` runs over the repository itself. A
  generated explanation could in principle reference a secret pattern
  the validator doesn't recognize (e.g. a Google API key) without being
  flagged, even though the original file would have been caught by the
  repository-wide scan.
- Diagram layout is basic Mermaid flowcharts/sequence diagrams — no manual
  layout tuning.
- No persistent database — each run is a fresh temp folder, cleared when
  the user clicks "Analyze another repository" or restarts the app. (An
  optional SQLite status store is allowed by Brief §9 but not implemented
  in V0.)
- Root-folder detection only collapses the single-nested-folder case
  (e.g. GitHub's "Download ZIP" wrapper folder). A ZIP with multiple
  top-level folders and no single root is inventoried as-is rather than
  having a root inferred.
- Important-file selection is hard-capped at the top 20 by heuristic
  score (`important_files.py`), regardless of repository size — a very
  large or unusually organized repo may have relevant files excluded
  from LLM analysis. Only the first 80 relationship records are included
  in the evidence sent to the LLM, for the same reason.
- Secret scanning (`secrets.py`) only reads the first 200KB of each file
  and only checks recognized code/config extensions — a secret embedded
  deeper in a very large file, or in an unlisted file type, would be
  missed.
- Large repositories (thousands of files) will be slow, since
  `important_files.py` scores every included file in Python before
  sending only the top ~20 to the LLM.
- Mermaid diagrams render via the public mermaid.ink service, so diagram
  preview requires internet access at view time (the `.mmd` source is
  also included in the download ZIP so it can be rendered elsewhere).
- Groq's free tier has a daily token cap shared across all calls in the
  app. Heavy back-to-back testing can exhaust it; `llm_client.py` surfaces
  this as a clear error with a retry-after time rather than a raw
  stack trace.
- Optional database ER diagram (Brief §6.4) is not implemented in V0 —
  only the three mandatory diagrams (architecture, user flow, repo map)
  are generated.

## 23. Final Submission Checklist (Brief §19)

- [x] Source code (this repository)
- [x] Setup instructions (§5 above)
- [x] Architecture summary (§3 above)
- [x] Sample `.env` file with no real secrets (`.env.example`)
- [x] Working application — confirmed running locally
- [x] Two sample repository scans — completed per §21
- [x] Two generated explanation ZIP files — downloads saved
- [x] List of supported technologies (§17 above)
- [x] List of known limitations (§22 above)
- [x] Short screen recording of the complete user journey

---

**Submitted by:** Mansi Bagal