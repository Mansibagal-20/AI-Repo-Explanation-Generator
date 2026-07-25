"""
V0 Build: AI Repository Explanation Generator
Single Streamlit app implementing the full wizard described in the assignment doc:
Upload -> Product context -> Technical level -> Scan -> Results -> Download

UI/UX note: all visual styling lives in core/ui.py. This file still owns every
piece of state, every pipeline call, and every button's behavior exactly as
before - only the presentation around them changed.
"""
import os
import tempfile
import traceback

import streamlit as st
from dotenv import load_dotenv

from core.pipeline import run_pipeline
from core.extractor import cleanup_project
from core import diagrams
from core import ui

load_dotenv()

st.set_page_config(page_title="Repo Explainer", page_icon="🧭", layout="wide")
ui.inject_css()

if "step" not in st.session_state:
    st.session_state.step = 1
if "results" not in st.session_state:
    st.session_state.results = None
if "workdir" not in st.session_state:
    st.session_state.workdir = tempfile.mkdtemp(prefix="repo_explainer_")
st.session_state.setdefault("level", "beginner")


def goto(step):
    st.session_state.step = step


ui.render_hero()
ui.render_stepper(st.session_state.step)

LEVELS = [
    ("beginner", "Beginner", "🌱", "Plain-language explanations with minimal jargon. Great if you're new to this codebase or to code in general."),
    ("product", "Product / Semi-Technical", "🧭", "Balanced explanations for PMs and stakeholders who know the product but not the implementation."),
    ("developer", "Developer", "🛠️", "Full technical depth: architecture decisions, code references, and implementation detail."),
]

# ---------------------------------------------------------------- STEP 1
if st.session_state.step == 1:
    with st.container(border=True):
        ui.card_title("📦", "Upload your repository", "Drop a ZIP file of your codebase to get started")
        uploaded = st.file_uploader("Upload a ZIP file of the repository", type=["zip"], label_visibility="collapsed")
        if uploaded is not None:
            st.session_state.zip_bytes = uploaded.getvalue()
            st.success(f"**{uploaded.name}** loaded · {len(st.session_state.zip_bytes)/1024:.0f} KB")

        st.write("")
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Next ➜", disabled="zip_bytes" not in st.session_state, type="primary", use_container_width=True):
                goto(2)
                st.rerun()

# ---------------------------------------------------------------- STEP 2
elif st.session_state.step == 2:
    with st.container(border=True):
        ui.card_title("🧩", "Product context", "Optional — helps tailor explanations, but never overrides what's actually found in the code")
        st.session_state.product_description = st.text_area(
            "Product description",
            placeholder="e.g. This is a lead-management app where users create leads, assign them to reps, and track progress.",
            value=st.session_state.get("product_description", ""),
        )
        st.session_state.feature_to_trace = st.text_input(
            "Important feature you want explained",
            placeholder="e.g. Explain how a new lead is created and saved.",
            value=st.session_state.get("feature_to_trace", ""),
        )
        st.write("")
        c1, c2 = st.columns([1, 1])
        with c1:
            if st.button("⟵ Back", use_container_width=True):
                goto(1); st.rerun()
        with c2:
            if st.button("Next ➜", type="primary", use_container_width=True):
                goto(3); st.rerun()

# ---------------------------------------------------------------- STEP 3
elif st.session_state.step == 3:
    with st.container(border=True):
        ui.card_title("🎚️", "Select your technical understanding", "This changes HOW things are explained — the underlying facts stay identical across all three")

        cols = st.columns(3)
        for col, (key, title, icon, desc) in zip(cols, LEVELS):
            with col:
                selected = st.session_state.level == key
                with st.container(border=True):
                    tag = '<span class="re-level-selected-tag">✓ Selected</span>' if selected else ""
                    st.markdown(
                        f'<div class="re-level-title">{icon} {title}</div>'
                        f'<div class="re-level-desc">{desc}</div>{tag}',
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        "Selected" if selected else "Choose",
                        key=f"choose_{key}",
                        use_container_width=True,
                        type="primary" if selected else "secondary",
                    ):
                        st.session_state.level = key
                        st.rerun()

        st.write("")
        c1, c2 = st.columns([1, 1])
        with c1:
            if st.button("⟵ Back", use_container_width=True):
                goto(2); st.rerun()
        with c2:
            if st.button("Start Analysis ➜", type="primary", use_container_width=True):
                goto(4); st.rerun()

# ---------------------------------------------------------------- STEP 4
elif st.session_state.step == 4:
    with st.container(border=True):
        ui.card_title("🔍", "Scanning your repository", "Sit tight — this usually takes under a minute")
        ui.render_scan_progress_bar()
        log_placeholder = st.empty()
        scan_log = []

        def progress_cb(stage_label):
            scan_log.append(stage_label)
            log_placeholder.markdown(ui.render_scan_log(scan_log), unsafe_allow_html=True)

        try:
            results = run_pipeline(
                zip_bytes=st.session_state.zip_bytes,
                workdir=st.session_state.workdir,
                product_description=st.session_state.get("product_description", ""),
                feature_to_trace=st.session_state.get("feature_to_trace", ""),
                level=st.session_state.get("level", "beginner"),
                progress_cb=progress_cb,
            )
            st.session_state.results = results
            goto(5)
            st.rerun()
        except Exception as e:
            st.error(f"**Analysis failed:** {e}")
            with st.expander("Technical details"):
                st.code(traceback.format_exc())
            if st.button("⟵ Back to start"):
                goto(1); st.rerun()

# ---------------------------------------------------------------- STEP 5
elif st.session_state.step == 5 and st.session_state.results:
    r = st.session_state.results

    with st.container(border=True):
        ui.card_title("✨", "Your repository, explained", "Explore each section below, or grab the full package")
        ui.render_tech_badges(r["tech"])

        st.write("")
        st.markdown(
            '<div class="re-download-hero"><h3>📦 Complete explanation package</h3>'
            "<p>Includes every section as Markdown, all diagrams as Mermaid source, "
            "and a technology/validation metadata report.</p></div>",
            unsafe_allow_html=True,
        )
        st.download_button(
            "⬇️ Download Complete Explanation Package (.zip)",
            data=r["output_zip_bytes"],
            file_name=f"repo_explanation_{r['project_id']}.zip",
            mime="application/zip",
            type="primary",
        )

        if not r["validation_report"]["ok"]:
            st.warning("Validation flagged possible secret-like content in generated text. Review metadata/validation_report.json in the download before sharing.")

    st.write("")

    with st.container(border=True):
        tabs = st.tabs([
            "📘 Start Here", "🎯 Product Overview", "🛠️ Technology Stack", "🏗️ Architecture",
            "🧩 Components", "🔀 Main User Flow", "🗂️ Repository Guide", "⚙️ How to Run",
            "⚠️ Unknowns & Risks", "📊 Diagrams",
        ])

        section_map = [
            "Start Here", "Product Overview", "Technology Stack", "Architecture Explanation",
            "Important Component Guide", "Main User Flow", "Repository Guide",
            "How to Run the Product", "Unknowns and Risks",
        ]
        for tab, section_name in zip(tabs[:-1], section_map):
            with tab:
                st.markdown(r["sections"].get(section_name, "_No content generated for this section._"))

        def show_diagram(title, mermaid_code):
            st.markdown(f"#### {title}")
            result = diagrams.render_mermaid(mermaid_code)
            if result["ok"]:
                st.image(result["url"], use_container_width=True)
                with st.expander("View Mermaid source"):
                    st.code(mermaid_code, language="text")
            else:
                st.warning(
                    f"Couldn't render this diagram as an image ({result['error']}). "
                    "Showing the Mermaid source instead — you can paste it into "
                    "https://mermaid.live to view it."
                )
                st.code(mermaid_code, language="text")

        with tabs[-1]:
            show_diagram("System Architecture", r["diagrams"]["architecture"])
            show_diagram("Main User Flow", r["diagrams"]["user_flow_sequence"])
            show_diagram("Repository Map", r["diagrams"]["repo_map"])

    st.write("")
    col1, _ = st.columns([1, 4])
    with col1:
        if st.button("🔄 Analyze another repository", use_container_width=True):
            cleanup_project(st.session_state.workdir, r["project_id"])
            st.session_state.results = None
            st.session_state.pop("zip_bytes", None)
            st.session_state.pop("product_description", None)
            st.session_state.pop("feature_to_trace", None)
            st.session_state.level = "beginner"
            goto(1)
            st.rerun()

    ui.render_footer()