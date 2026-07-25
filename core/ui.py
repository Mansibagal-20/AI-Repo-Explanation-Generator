"""
Presentation layer only. Nothing in this module touches pipeline logic,
session-state contracts, or return values used elsewhere in the app -
it just renders nicer HTML/CSS around the same data. Safe to change
freely without affecting Stage 1-11 behavior.
"""
import html
import streamlit as st

STEP_META = [
    ("1", "Upload", "📦"),
    ("2", "Context", "🧩"),
    ("3", "Level", "🎚️"),
    ("4", "Scan", "🔍"),
    ("5", "Results", "✨"),
]

STAGE_ICON_RULES = [
    ("extract", "📦"),
    ("read", "📖"),
    ("detect", "🧬"),
    ("important", "🎯"),
    ("mapping", "🕸️"),
    ("relationship", "🕸️"),
    ("flow", "🧭"),
    ("generating:", "✍️"),
    ("generat", "✨"),
    ("diagram", "🗺️"),
    ("prepar", "📦"),
    ("download", "📦"),
]


def stage_icon(label: str) -> str:
    lower = label.lower()
    for needle, icon in STAGE_ICON_RULES:
        if needle in lower:
            return icon
    return "⚙️"


def inject_css():
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

:root{
  --accent-1:#6D5EF8;
  --accent-2:#8B5CF6;
  --accent-3:#22D3EE;
  --ink:#161329;
  --ink-soft:#5B5773;
  --surface:#FFFFFF;
  --surface-muted:#F6F5FC;
  --border-soft:#E7E4F5;
  --success:#12B76A;
  --warning:#F59E0B;
  --danger:#F04438;
  --radius-lg:18px;
  --radius-md:14px;
  --shadow-card:0 1px 2px rgba(23,17,64,.04), 0 8px 24px rgba(23,17,64,.06);
  --shadow-card-hover:0 4px 10px rgba(23,17,64,.06), 0 16px 40px rgba(23,17,64,.10);
}

html, body, [class*="css"]{
  font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif !important;
}
code, pre, .stCode, [data-testid="stCodeBlock"] *{
  font-family:'JetBrains Mono','SFMono-Regular',Consolas,monospace !important;
}

.stApp{
  background:
    radial-gradient(1200px 480px at 12% -8%, rgba(109,94,248,.10), transparent 60%),
    radial-gradient(900px 420px at 105% 0%, rgba(34,211,238,.10), transparent 55%),
    var(--surface-muted);
}

/* hide dev chrome for a production feel */
#MainMenu{visibility:hidden;}
footer{visibility:hidden;}
[data-testid="stToolbar"]{right:1rem;}
[data-testid="stDecoration"]{display:none;}

.block-container{
  padding-top:2rem;
  padding-bottom:3rem;
  max-width:1080px;
}

/* ---------- Hero ---------- */
.re-hero{
  display:flex; align-items:center; gap:16px;
  margin-bottom:6px;
}
.re-hero-badge{
  width:52px; height:52px; border-radius:16px; flex:0 0 auto;
  display:flex; align-items:center; justify-content:center; font-size:26px;
  background:linear-gradient(135deg,var(--accent-1),var(--accent-2));
  box-shadow:0 8px 20px rgba(109,94,248,.35);
}
.re-hero h1{
  font-size:1.65rem; font-weight:800; letter-spacing:-0.02em;
  margin:0; color:var(--ink); line-height:1.2;
}
.re-hero p{
  margin:2px 0 0 0; color:var(--ink-soft); font-size:0.98rem;
}
.re-pill-row{ display:flex; gap:8px; margin:14px 0 22px 0; flex-wrap:wrap;}
.re-pill{
  font-size:.72rem; font-weight:600; color:var(--accent-1);
  background:rgba(109,94,248,.09); border:1px solid rgba(109,94,248,.18);
  padding:4px 10px; border-radius:999px; letter-spacing:.01em;
}

/* ---------- Stepper ---------- */
.re-stepper{ display:flex; align-items:flex-start; margin:8px 0 26px 0; }
.re-step{ display:flex; flex-direction:column; align-items:center; flex:1; position:relative;}
.re-step-circle{
  width:34px; height:34px; border-radius:50%;
  display:flex; align-items:center; justify-content:center;
  font-size:14px; font-weight:700; z-index:2;
  border:2px solid var(--border-soft); background:#fff; color:var(--ink-soft);
  transition:all .25s ease;
}
.re-step.done .re-step-circle{
  background:linear-gradient(135deg,var(--accent-1),var(--accent-2)); border-color:transparent;
  color:#fff; box-shadow:0 4px 12px rgba(109,94,248,.35);
}
.re-step.active .re-step-circle{
  border-color:var(--accent-1); color:var(--accent-1); background:#fff;
  box-shadow:0 0 0 4px rgba(109,94,248,.14);
}
.re-step-label{
  font-size:.74rem; margin-top:7px; font-weight:600; color:var(--ink-soft);
  text-align:center; white-space:nowrap;
}
.re-step.active .re-step-label, .re-step.done .re-step-label{ color:var(--ink); }
.re-step-line{
  position:absolute; top:17px; left:-50%; width:100%; height:2px;
  background:var(--border-soft); z-index:1;
}
.re-step.done .re-step-line{ background:linear-gradient(90deg,var(--accent-1),var(--accent-2)); }
.re-step:first-child .re-step-line{ display:none; }

@media (max-width:640px){
  .re-step-label{ display:none; }
}

/* ---------- Cards (native bordered containers) ---------- */
[data-testid="stVerticalBlockBorderWrapper"]{
  animation:reFadeIn .35s ease;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) > div{
  border-radius:var(--radius-lg) !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]{
  gap:0.6rem;
}
div[data-testid="stVerticalBlockBorderWrapper"]{
  background:var(--surface);
  border:1px solid var(--border-soft) !important;
  border-radius:var(--radius-lg) !important;
  box-shadow:var(--shadow-card);
  padding:4px 2px;
}

@keyframes reFadeIn{ from{opacity:0; transform:translateY(4px);} to{opacity:1; transform:translateY(0);} }

.re-card-title{
  display:flex; align-items:center; gap:10px; margin:2px 0 4px 0;
}
.re-card-title .icon{
  width:34px; height:34px; border-radius:10px; display:flex; align-items:center;
  justify-content:center; font-size:17px; background:var(--surface-muted);
  border:1px solid var(--border-soft);
}
.re-card-title h3{ margin:0; font-size:1.08rem; font-weight:700; color:var(--ink); }
.re-card-sub{ color:var(--ink-soft); font-size:.86rem; margin:0 0 14px 44px; }

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button{
  border-radius:11px !important; font-weight:600 !important;
  border:1px solid var(--border-soft) !important;
  transition:transform .12s ease, box-shadow .12s ease !important;
  padding:0.5rem 1.1rem !important;
}
.stButton > button:hover, .stDownloadButton > button:hover{
  transform:translateY(-1px);
  box-shadow:0 6px 16px rgba(23,17,64,.10);
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"]{
  background:linear-gradient(135deg,var(--accent-1),var(--accent-2)) !important;
  border:none !important; color:#fff !important;
  box-shadow:0 6px 18px rgba(109,94,248,.35) !important;
}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover{
  box-shadow:0 10px 24px rgba(109,94,248,.45) !important;
}
.stButton > button[kind="secondary"]{ background:#fff !important; color:var(--ink) !important; }

/* ---------- Inputs ---------- */
.stTextInput input, .stTextArea textarea{
  border-radius:11px !important; border:1.5px solid var(--border-soft) !important;
  background:var(--surface) !important;
}
.stTextInput input:focus, .stTextArea textarea:focus{
  border-color:var(--accent-1) !important;
  box-shadow:0 0 0 3px rgba(109,94,248,.14) !important;
}

/* ---------- File uploader ---------- */
[data-testid="stFileUploaderDropzone"]{
  border-radius:var(--radius-md) !important;
  border:1.5px dashed rgba(109,94,248,.35) !important;
  background:linear-gradient(180deg, rgba(109,94,248,.04), rgba(139,92,246,.02)) !important;
}

/* ---------- Alerts ---------- */
[data-testid="stAlert"]{
  border-radius:var(--radius-md) !important;
  border:1px solid var(--border-soft) !important;
}

/* ---------- Tabs ---------- */
[data-testid="stTabs"] [data-baseweb="tab-list"]{
  gap:2px; border-bottom:1.5px solid var(--border-soft);
}
[data-testid="stTabs"] button[data-baseweb="tab"]{
  height:42px; font-weight:600; color:var(--ink-soft);
  border-radius:10px 10px 0 0 !important;
}
[data-testid="stTabs"] button[aria-selected="true"]{
  color:var(--accent-1) !important;
  background:rgba(109,94,248,.07) !important;
}
[data-testid="stTabs"] [data-testid="stMarkdownContainer"]{
  padding-top:4px;
}

/* ---------- Expander ---------- */
[data-testid="stExpander"]{
  border-radius:var(--radius-md) !important; border:1px solid var(--border-soft) !important;
  background:var(--surface);
}

/* ---------- Metrics ---------- */
[data-testid="stMetric"]{
  background:var(--surface); border:1px solid var(--border-soft);
  border-radius:var(--radius-md); padding:12px 14px; box-shadow:var(--shadow-card);
}
[data-testid="stMetricLabel"]{ color:var(--ink-soft) !important; }

/* ---------- Progress bar ---------- */
.stProgress > div > div > div{
  background:linear-gradient(90deg,var(--accent-1),var(--accent-3)) !important;
  border-radius:999px !important;
}
.stProgress > div > div{ border-radius:999px !important; background:var(--border-soft) !important; }

/* ---------- Badges / pills used in tech summary ---------- */
.re-badge-row{ display:flex; flex-wrap:wrap; gap:8px; margin:6px 0 2px 0; }
.re-badge{
  font-size:.8rem; font-weight:600; padding:6px 12px; border-radius:999px;
  background:var(--surface-muted); border:1px solid var(--border-soft); color:var(--ink);
  display:inline-flex; align-items:center; gap:6px;
}
.re-badge.accent{ background:rgba(109,94,248,.10); border-color:rgba(109,94,248,.25); color:var(--accent-1); }
.re-badge.mono{ font-family:'JetBrains Mono',monospace; font-size:.74rem; }

/* ---------- Scan log ---------- */
.re-scanbar-track{
  height:8px; border-radius:999px; background:var(--border-soft); overflow:hidden; margin-bottom:22px;
}
.re-scanbar-fill{
  height:100%; width:40%; border-radius:999px;
  background:linear-gradient(90deg, var(--accent-1), var(--accent-3), var(--accent-1));
  background-size:200% 100%;
  animation:reShimmer 1.4s linear infinite;
}
@keyframes reShimmer{ 0%{background-position:0% 0;} 100%{background-position:200% 0;} }

.re-log{ display:flex; flex-direction:column; gap:0; }
.re-log-item{
  display:flex; align-items:center; gap:12px; padding:9px 4px;
  border-bottom:1px dashed var(--border-soft);
  animation:reFadeIn .3s ease;
}
.re-log-item:last-child{ border-bottom:none; }
.re-log-icon{
  width:26px; height:26px; border-radius:8px; flex:0 0 auto;
  display:flex; align-items:center; justify-content:center; font-size:13px;
}
.re-log-item.done .re-log-icon{ background:rgba(18,183,106,.12); color:var(--success); }
.re-log-item.active .re-log-icon{ background:rgba(109,94,248,.12); color:var(--accent-1);
  animation:rePulse 1.1s ease-in-out infinite; }
@keyframes rePulse{ 0%,100%{ transform:scale(1); } 50%{ transform:scale(1.15); } }
.re-log-text{ font-size:.9rem; color:var(--ink-soft); font-weight:500; }
.re-log-item.active .re-log-text{ color:var(--ink); font-weight:600; }
.re-log-item.done .re-log-text{ color:var(--ink); }

/* ---------- Level selection cards ---------- */
.re-level-title{ display:flex; align-items:center; gap:8px; font-weight:700; color:var(--ink); font-size:.98rem; margin-bottom:2px;}
.re-level-desc{ color:var(--ink-soft); font-size:.82rem; line-height:1.4; margin-bottom:6px; }
.re-level-selected-tag{
  font-size:.68rem; font-weight:700; color:#fff; background:linear-gradient(135deg,var(--accent-1),var(--accent-2));
  padding:2px 9px; border-radius:999px; display:inline-block; margin-bottom:6px;
}

/* ---------- Download hero ---------- */
.re-download-hero{
  border-radius:var(--radius-lg);
  padding:22px 24px;
  background:linear-gradient(135deg, rgba(109,94,248,.10), rgba(34,211,238,.08));
  border:1px solid rgba(109,94,248,.20);
  margin-bottom:6px;
}
.re-download-hero h3{ margin:0 0 4px 0; color:var(--ink); font-size:1.15rem; font-weight:800; }
.re-download-hero p{ margin:0 0 14px 0; color:var(--ink-soft); font-size:.9rem; }

/* ---------- Divider ---------- */
hr{ border-color:var(--border-soft) !important; margin:1.4rem 0 !important; }

/* ---------- Diagram frame ---------- */
.re-diagram-frame{
  border:1px solid var(--border-soft); border-radius:var(--radius-md);
  padding:14px; background:#fff; text-align:center; margin-bottom:10px;
}
[data-testid="stImage"] img{
  border-radius:var(--radius-md) !important;
  border:1px solid var(--border-soft) !important;
  box-shadow:var(--shadow-card) !important;
  background:#fff !important;
  padding:10px;
}

/* footer */
.re-footer{
  text-align:center; color:var(--ink-soft); font-size:.78rem; margin-top:2.4rem;
}
</style>
""",
        unsafe_allow_html=True,
    )


def render_hero():
    st.markdown(
        """
<div class="re-hero">
  <div class="re-hero-badge">🧭</div>
  <div>
    <h1>Repo Explainer</h1>
    <p>Upload a codebase. Get a personalized, visual tutorial explaining how it works.</p>
  </div>
</div>
<div class="re-pill-row">
  <span class="re-pill">AI-generated</span>
  <span class="re-pill">Multi-level explanations</span>
  <span class="re-pill">Architecture diagrams</span>
</div>
""",
        unsafe_allow_html=True,
    )


def render_stepper(current_step: int):
    items = []
    for idx, (num, label, icon) in enumerate(STEP_META, start=1):
        state = "done" if idx < current_step else ("active" if idx == current_step else "")
        circle = "✓" if idx < current_step else icon
        items.append(
            f'<div class="re-step {state}"><div class="re-step-line"></div>'
            f'<div class="re-step-circle">{circle}</div>'
            f'<div class="re-step-label">{html.escape(label)}</div></div>'
        )
    st.markdown(f'<div class="re-stepper">{"".join(items)}</div>', unsafe_allow_html=True)


def card_title(icon: str, title: str, subtitle: str = ""):
    sub = f'<p class="re-card-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<div class="re-card-title"><div class="icon">{icon}</div><h3>{html.escape(title)}</h3></div>{sub}',
        unsafe_allow_html=True,
    )


def render_scan_progress_bar():
    st.markdown(
        '<div class="re-scanbar-track"><div class="re-scanbar-fill"></div></div>',
        unsafe_allow_html=True,
    )


def render_scan_log(log_items):
    """log_items: list[str] in chronological order. Last item is 'active'."""
    rows = []
    n = len(log_items)
    for i, label in enumerate(log_items):
        state = "active" if i == n - 1 else "done"
        icon = "⏳" if state == "active" else "✓"
        rows.append(
            f'<div class="re-log-item {state}">'
            f'<div class="re-log-icon">{icon}</div>'
            f'<div class="re-log-text">{html.escape(label)}</div></div>'
        )
    return f'<div class="re-log">{"".join(rows)}</div>'


def render_tech_badges(tech: dict):
    frameworks = list(tech.get("frameworks", {}).keys())
    languages = sorted(tech.get("languages", {}).items(), key=lambda kv: -kv[1])[:6]
    pkg_managers = tech.get("package_managers", [])

    parts = ['<div class="re-badge-row">']
    for label in frameworks[:8]:
        parts.append(f'<span class="re-badge accent">🧩 {html.escape(label)}</span>')
    for ext, count in languages:
        parts.append(f'<span class="re-badge mono">{html.escape(ext)} · {count}</span>')
    for pm in pkg_managers:
        parts.append(f'<span class="re-badge">📦 {html.escape(pm)}</span>')
    if tech.get("has_docker"):
        parts.append('<span class="re-badge">🐳 Docker</span>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_footer():
    st.markdown(
        '<div class="re-footer">Generated locally from your uploaded repository · '
        "Nothing is stored after your session ends</div>",
        unsafe_allow_html=True,
    )