# PromptOpt: AI-Driven Prompt Effectiveness Prediction using Bayesian Search and Gradient-Based Prompt Refinement

PromptOpt is an ML engineering tool designed for IEEE publication. It evaluates, scores, and iteratively optimizes LLM prompts using Bayesian search, meta-prompting, and vector caching.

---

## 👥 Team Responsibilities & Project Structure

The project is divided into three major engineering modules:

1. **Member 1: Prompt Analysis & Evaluation (This Module)**
   * Responsible for assessing prompt quality, detecting weaknesses, calculating overall prompt quality scores, and comparing original vs. optimized responses.
   * **Module Path**: [`member1/`](file:///c:/Users/Administrator/Desktop/AI-Prompt-Optimizer/member1/)
   * **Documentation**: See [`member1/README.md`](file:///c:/Users/Administrator/Desktop/AI-Prompt-Optimizer/member1/README.md) for full instructions and formulas.
   
2. **Member 2: Prompt Optimization (Upcoming)**
   * Responsible for Bayesian search algorithms and gradient-based prompt refinement loops.
   
3. **Member 3: Integration & UI (Upcoming)**
   * Responsible for FastAPI/Streamlit components, database caching, and hosting LLM API integrations.

---

## 🚀 Getting Started (Member 1 Module)

To set up and run Member 1's Prompt Analysis and Response Evaluation module locally:

1. **Setup the Virtual Environment**:
   ```cmd
   setup_venv.bat
   ```
   *(Creates a `.venv` virtual environment and installs dependencies from `requirements.txt`.)*
   
2. **Activate the Environment**:
   * Command Prompt: `.venv\Scripts\activate.bat`
   * PowerShell: `.venv\Scripts\Activate.ps1`
   
3. **Run Unit Tests**:
   ```bash
   pytest member1/tests/
   ```

4. **Run the Demonstration**:
   ```bash
   python member1/integration_demo.py
   ```

## Requirements Files

- `backend/requirements.txt` — Backend API and optimization engine dependencies. Used by `infrastructure/Dockerfile.backend`. For local backend installation, run `pip install -r backend/requirements.txt`.
- `frontend/requirements.txt` — Streamlit frontend dependencies. Used by `infrastructure/Dockerfile.frontend`. For local frontend installation, run `pip install -r frontend/requirements.txt`.
- `requirements.txt` — Minimal local/testing dependency set containing core ML/embedding libraries and pytest. It is not used by either Dockerfile.

## API Key Configuration

Provider API keys are managed by the project administrator in the root `.env` file (not by end users in the application UI) and are supplied exclusively to the backend service via Docker Compose (`env_file`).

Supported backend environment variables:
- `OPENAI_API_KEY`
- `GEMINI_API_KEY`
- `ANTHROPIC_API_KEY`
- `GROQ_API_KEY`

Copy `.env.example` (if present) to `.env` and set your own keys locally. Keep `.env` private and never commit API keys to Git or expose them in frontend code.


## Response Evaluation & Embedding Model

Response evaluation is performed by `evaluate_response()` in `optimization/evaluation/response_evaluator.py` and exposed through `POST /evaluate`.

### Evaluation Dimensions & Weights
- **Relevance:** 20%
- **Accuracy:** 20%
- **Completeness:** 20% (intent-aware for brevity)
- **Coherence:** 15%
- **Helpfulness:** 15%
- **Semantic Similarity:** 10%

### Embedding Model & Fallback
- Uses `all-MiniLM-L6-v2` via Sentence Transformers (`sentence-transformers>=2.2.0` and `scikit-learn>=1.0.0`), loaded lazily and cached in `optimization/evaluation/model_cache`.
- If the embedding model is unavailable, token-overlap (Jaccard) similarity is used as a fallback.


## Frontend Pages & Navigation

Navigation is managed in-process by `frontend/App.py` (`VIEW_DISPATCH`) and `frontend/utils/ui.py` (`NAV_ITEMS`).

- **Dashboard** — Overview metrics, Quick Actions, and recent activity (supports guest session data and signed-in DB records).
- **Optimization** — Prompt Editor, seven-dimension analysis, hybrid optimization, and Provider-Generated Output (supports guest and signed-in users).
- **Compare Models** — Multi-model benchmarking (at least two models), comparison summary, charts, and response output inspection (supports guest and signed-in users).
- **History** — Search, filter, paginate, inspect, reuse, and delete saved prompt records (**sign-in required**).
- **Prompt Templates** — Curated domain templates that load into Optimization (supports guest and signed-in users).
- **Settings** — Default provider/model, optimization parameters, and application preferences (supports guest and signed-in users).
- **Profile / Authentication** — Sign-in, registration, profile, and password management.


The primary FastAPI entry point is `backend.main:app`. The root-level `api.py` is a compatibility wrapper that re-exports `app` for convenience when running `uvicorn api:app` locally.
