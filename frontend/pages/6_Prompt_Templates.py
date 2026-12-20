import streamlit as st
from utils.ui import PALETTE, init_session_state, lucide_icon, render_empty_state, render_header

init_session_state()

render_header(
    "Prompt Templates",
    "Browse reusable prompt templates organized by domain category. View, copy, or load directly into New Optimization.",
    icon_name="library",
)

CATEGORIES = [
    "All",
    "General",
    "Coding",
    "Education",
    "Summarization",
    "Data Analysis",
    "Creative Writing",
]

TEMPLATES = [
    {
        "id": "gen_structured_brief",
        "title": "Structured Executive Brief",
        "category": "General",
        "description": "General-purpose structured response template with role, constraints, and numbered sections.",
        "prompt": (
            "Act as a senior domain analyst. Explain [TOPIC] clearly for a mixed technical and non-technical audience.\n"
            "Constraints: Stay factual, avoid filler language, and keep the total response under 300 words.\n"
            "Output Format: Return a brief 2-sentence overview followed by 4 numbered key takeaways."
        ),
    },
    {
        "id": "gen_decision_matrix",
        "title": "Pros, Cons & Recommendation",
        "category": "General",
        "description": "Evaluate options systematically with clear comparison criteria.",
        "prompt": (
            "Compare [OPTION A] and [OPTION B] for the following use case: [USE CASE].\n"
            "Constraints: Highlight practical trade-offs, operational risks, and suitability criteria.\n"
            "Output Format: Markdown comparison table followed by a concise recommendation."
        ),
    },
    {
        "id": "code_review",
        "title": "Code Review & Refactoring",
        "category": "Coding",
        "description": "Inspect code for bugs, edge cases, complexity, and maintainability.",
        "prompt": (
            "Review the following Python function for bugs, edge cases, and time/space complexity. "
            "Suggest a cleaner, well-typed refactor.\n"
            "Constraints: Preserve the public function signature and do not introduce external dependencies.\n"
            "Output Format: 1) Findings list by severity, 2) Refactored code block, 3) Complexity summary.\n\n"
            "Code:\n[PASTE CODE HERE]"
        ),
    },
    {
        "id": "code_unit_tests",
        "title": "Pytest Unit Test Generator",
        "category": "Coding",
        "description": "Generate deterministic unit tests covering normal, boundary, and error paths.",
        "prompt": (
            "Act as a QA automation engineer. Write pytest unit tests for the module described below.\n"
            "Constraints: Include normal cases, boundary inputs, and invalid-type error handling. Avoid mocked network calls unless required.\n"
            "Output Format: Single Python test file with descriptive test names and brief docstrings.\n\n"
            "Target Specification:\n[DESCRIBE FUNCTION OR PASTE CODE]"
        ),
    },
    {
        "id": "edu_concept_scaffold",
        "title": "Step-by-Step Concept Tutor",
        "category": "Education",
        "description": "Explain complex academic or engineering topics with intuition and a worked example.",
        "prompt": (
            "Act as a university instructor. Teach [CONCEPT] to an undergraduate student with basic programming background.\n"
            "Constraints: Avoid unexplained jargon. Build intuition before formal definitions.\n"
            "Output Format: 1) Core intuition, 2) Formal summary, 3) Worked numerical or code example, 4) Two self-check questions."
        ),
    },
    {
        "id": "edu_study_guide",
        "title": "Exam Revision Sheet",
        "category": "Education",
        "description": "Synthesize lecture notes into key definitions, formulas, and common pitfalls.",
        "prompt": (
            "Create a concise study guide from the material below for exam preparation.\n"
            "Constraints: Focus on core definitions, relationships between concepts, and common misconceptions.\n"
            "Output Format: Bullet points grouped by subtopic plus 3 practice questions with short answers.\n\n"
            "Notes:\n[PASTE NOTES HERE]"
        ),
    },
    {
        "id": "sum_tech_article",
        "title": "Technical Article Summary",
        "category": "Summarization",
        "description": "Distill engineering articles into concise executive bullet points.",
        "prompt": (
            "Summarize the following technical article into 3 concise bullet points for an engineering manager.\n"
            "Constraints: Focus on architectural decisions, measurable limitations, and operational impact. Do not invent claims not present in the source.\n"
            "Output Format: 3 bullet points (max 25 words each) + 1-sentence conclusion.\n\n"
            "Article:\n[PASTE TEXT HERE]"
        ),
    },
    {
        "id": "sum_meeting_notes",
        "title": "Action-Oriented Meeting Digest",
        "category": "Summarization",
        "description": "Extract decisions, owners, and open questions from raw meeting transcripts.",
        "prompt": (
            "Summarize the following meeting transcript into key decisions and follow-up actions.\n"
            "Constraints: Clearly separate confirmed decisions from unresolved questions.\n"
            "Output Format: Sections for 'Decisions', 'Action Items (Owner / Task)', and 'Open Questions'.\n\n"
            "Transcript:\n[PASTE TRANSCRIPT HERE]"
        ),
    },
    {
        "id": "data_json_extract",
        "title": "Structured JSON Extraction",
        "category": "Data Analysis",
        "description": "Extract named entities into strict JSON without extraneous prose.",
        "prompt": (
            "Extract name, email, role, and company from the text below.\n"
            "Constraints: If a field is missing, set its value to null. Do not infer unstated values.\n"
            "Output Format: Return valid JSON only as a list of objects.\n\n"
            "Text:\n[PASTE UNSTRUCTURED TEXT HERE]"
        ),
    },
    {
        "id": "data_kpi_insights",
        "title": "Dataset Metric & Anomaly Review",
        "category": "Data Analysis",
        "description": "Analyze tabular metrics to identify trends, anomalies, and follow-up checks.",
        "prompt": (
            "Act as a data analyst. Review the dataset summary provided below and identify notable trends, outliers, and data quality risks.\n"
            "Constraints: Distinguish observed numbers from hypotheses. Suggest concrete validation checks.\n"
            "Output Format: Numbered findings with supporting figures and recommended next queries.\n\n"
            "Data Summary:\n[PASTE METRICS OR CSV SAMPLE]"
        ),
    },
    {
        "id": "creative_product_narrative",
        "title": "Product Feature Announcement",
        "category": "Creative Writing",
        "description": "Draft clear, grounded product communication tailored to a specific audience.",
        "prompt": (
            "Write a clear product update announcement introducing [FEATURE NAME] for [TARGET AUDIENCE].\n"
            "Constraints: Keep tone professional, concrete, and free of exaggerated marketing hype. Under 220 words.\n"
            "Output Format: Headline, 2-sentence problem/solution summary, and 3 benefit bullets."
        ),
    },
    {
        "id": "creative_scenario",
        "title": "Controlled Tone Narrative",
        "category": "Creative Writing",
        "description": "Create a short scenario or case vignette with explicit tone and length constraints.",
        "prompt": (
            "Write a realistic short vignette illustrating [SCENARIO OR THEME] in a [TONE] voice.\n"
            "Constraints: Stay between 150 and 250 words. Include concrete sensory details and a clear closing line.\n"
            "Output Format: Single cohesive narrative in 2-3 paragraphs."
        ),
    },
]

# Filter controls
f1, f2 = st.columns([1.2, 2.0])
selected_cat = f1.selectbox("Category", CATEGORIES)
search_q = f2.text_input("Search Templates", placeholder="Search by title, keyword, or output format...")

filtered = [
    t
    for t in TEMPLATES
    if (selected_cat == "All" or t["category"] == selected_cat)
    and (
        not search_q.strip()
        or search_q.lower() in t["title"].lower()
        or search_q.lower() in t["description"].lower()
        or search_q.lower() in t["prompt"].lower()
    )
]

st.caption(f"Showing {len(filtered)} template(s)")

if not filtered:
    render_empty_state(
        "No matching templates",
        "Try clearing the search query or selecting 'All' categories.",
        icon_name="library",
    )
    st.stop()

for tpl in filtered:
    with st.container(border=True):
        top_l, top_r = st.columns([3.0, 1.2])
        with top_l:
            st.markdown(
                f"{lucide_icon('library', 16, PALETTE['navy'])} **{tpl['title']}** "
                f'<span class="po-pill po-pill-accent" style="margin-left:8px;">{tpl["category"]}</span>',
                unsafe_allow_html=True,
            )
            st.caption(tpl["description"])
        with top_r:
            if st.button("Use in New Optimization", key=f"use_tpl_{tpl['id']}", type="primary", use_container_width=True):
                st.session_state["prompt_name"] = tpl["title"]
                st.session_state["prompt"] = tpl["prompt"]
                st.session_state["task_category"] = tpl["category"]
                st.session_state["analysis"] = None
                st.session_state["optimization"] = None
                st.session_state["active_view"] = "New Optimization"
                st.rerun()

        with st.expander("View & Copy Template", expanded=False):
            st.caption("Use the copy button in the top-right corner of the code block below.")
            st.code(tpl["prompt"], language="text")
