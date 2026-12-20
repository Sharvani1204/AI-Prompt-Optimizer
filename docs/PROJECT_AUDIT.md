# PromptOpt – Project Audit & Restructuring Plan

## 1. Executive Summary
**Project:** PROMPTOPT – AI-Driven Prompt Effectiveness Prediction and Optimization System  
**Stack:** Python 3.11+, FastAPI (Backend), Streamlit (Frontend), SQLite + SQLAlchemy (Persistence), Scikit-Optimize + Sentence-Transformers (Research Algorithms).

---

## 2. Existing File Inventory & Findings

### A. Duplicate / Unused Files Identified
1. **`promptopt_ui/styles.py`**: Unused legacy CSS file superseded by `promptopt_ui/utils/ui.py` (`_build_css()`).
2. **`promptopt_ui/pages/Profile.py`**: Unused legacy profile page with hardcoded demo data (`"Alex Rivera"`), superseded by `render_profile()` in `promptopt_ui/App.py` which is wired to `/auth/me`, `/auth/profile`, and `/auth/change-password`.

### B. Import & Path Issues Identified
1. **`api.py`** uses `sys.path.insert(0, ...)` and a `try/except ImportError` block to import `member2.optimizer` vs `app.member2.optimizer`.
2. **`member1/response_evaluator.py`** uses `os.path.join(...)` in `get_embedding_model()` without importing `os` (caught by fallback `except Exception`).
3. **`promptopt_ui/`** pages rely on `runpy.run_path(...)` from `App.py` and implicit `sys.path` resolution for `utils.ui`, `components`, and `api_client`.

### C. Missing Dependencies in `requirements.txt`
Root `requirements.txt` only lists 4 packages (`numpy`, `scikit-learn`, `sentence-transformers`, `pytest`), omitting:
- **Backend:** `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `scikit-optimize`, `python-dotenv`
- **Frontend:** `streamlit`, `requests`, `plotly`, `pandas`, `pillow`

### D. Database & Authentication Audit
- **`database.py`** defines 6 SQLAlchemy models: `PromptRecord`, `OptimizedPromptRecord`, `ResponseRecord`, `FeedbackRecord`, `UserRecord`, and `SessionRecord` backed by `promptopt.db`.
- Passwords use `hashlib.pbkdf2_hmac("sha256", ...)` with per-user random salts and `hmac.compare_digest`.
- **Gaps:**
  - `SessionRecord` does not enforce session expiration (`expires_at`).
  - `PromptRecord` does not have a `user_id` column for user-specific record isolation.
  - Auth routes and prompt/optimization routes are currently mixed in a single `api.py` file.

### E. Live vs. Simulated Functionality
- **Live:**
  - Member 1 7-dimension heuristic prompt analysis, scoring, and weakness detection (`member1/`).
  - Member 2 candidate generation, Bayesian Search (`skopt.Optimizer`), and gradient-inspired refinement (`app/member2/`).
  - Member 1 response evaluation (`sentence-transformers` with token-overlap fallback).
  - OpenAI GPT live generation in `/generate` when `OPENAI_API_KEY` is provided.
- **Simulated Fallback:**
  - Gemini, Claude, Llama (and GPT without `OPENAI_API_KEY`) use deterministic academic-grade simulated responses in `generate_llm_response()`.

---

## 3. Target Modular Architecture

```text
AI-Prompt-Optimizer/
├── frontend/                  # Streamlit application, pages, components, assets
├── backend/                   # FastAPI app, routers, schemas, services, security, config
├── optimization/              # Research algorithms (analysis, candidate_generation, bayesian_search, refinement, evaluation, llm_rewriter)
├── database/                  # SQLAlchemy connection, models, repository, migrations, init
├── tests/                     # unit/, integration/, authentication/, optimization/, api/
├── infrastructure/            # Dockerfiles, docker-compose.yml, .env.example
└── docs/                      # Architecture & audit documentation
```
