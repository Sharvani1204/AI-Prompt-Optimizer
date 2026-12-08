import os
from typing import Any, Dict, List, Optional
import requests
import streamlit as st

BASE_URL = os.environ.get("PROMPTOPT_API_URL", "http://localhost:8000")
USE_MOCKS = os.environ.get("USE_MOCKS", "false").lower() in ("1", "true", "yes")
TIMEOUT = 15


@st.cache_resource
def get_http_session() -> requests.Session:
    return requests.Session()


class APIClientError(Exception):
    """Raised when a backend API call fails."""


def _request(method: str, endpoint: str, **kwargs: Any) -> Any:
    url = f"{BASE_URL}{endpoint}"
    try:
        resp = get_http_session().request(method, url, timeout=TIMEOUT, **kwargs)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.ConnectionError as exc:
        raise APIClientError(f"Cannot connect to backend at {BASE_URL}. Is FastAPI running?") from exc
    except requests.exceptions.Timeout as exc:
        raise APIClientError(f"Request to {endpoint} timed out after {TIMEOUT}s.") from exc
    except requests.exceptions.HTTPError as exc:
        detail = exc.response.text if exc.response is not None else str(exc)
        raise APIClientError(f"API error ({exc.response.status_code}) on {endpoint}: {detail}") from exc


def _post(endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    return _request("POST", endpoint, json=payload)


def _get(endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
    return _request("GET", endpoint, params=params)


def analyze_prompt(prompt: str, task_category: str = "General") -> Dict[str, Any]:
    """POST /analyze -> metrics, score (0-100), grade, weaknesses."""
    if USE_MOCKS:
        return {
            "prompt_id": 1,  # TODO: match Pydantic field in api.py
            "score": 58.0,
            "grade": "C",
            "metrics": {
                "clarity": 72.0,
                "context": 44.0,
                "specificity": 55.0,
                "intent": 80.0,
                "constraints": 38.0,
                "output_format": 42.0,
                "examples": 30.0,
            },
            "weaknesses": [
                "Missing explicit output format specification.",
                "Insufficient constraints on length, tone, or boundaries.",
                "No few-shot examples provided for edge cases.",
            ],
        }
    # TODO: verify payload keys against api.py AnalyzeRequest
    return _post("/analyze", {"prompt": prompt, "task_category": task_category})


def optimize_prompt(
    prompt: str,
    target_llm: str = "GPT",
    task_category: str = "General",
    tau: int = 75,
    call_budget: int = 12,
    target_score: int = 80,
    examples: str = "",
) -> Dict[str, Any]:
    """POST /optimize -> Bayesian search + text feedback refinement."""
    if USE_MOCKS:
        return {
            "optimized_prompt": (
                f"Role: Expert assistant for {task_category}.\n"
                f"Task: {prompt.strip()}\n"
                "Constraints: Be concise, factual, and structured.\n"
                "Output Format: Return a numbered list with a 1-sentence summary."
            ),
            "initial_score": 58.0,
            "final_score": 84.5,
            "calls_used": 7,  # TODO: match api.py field
            "call_budget": call_budget,
            "intent_similarity": 0.87,  # TODO: match api.py field (floor 0.80)
            "pattern": "Few-Shot" if examples.strip() else "CoT",
            "pattern_reason": "Few-shot examples provided; structured reasoning improves specificity." if examples.strip() else "Task benefits from explicit step-by-step reasoning cues.",
            "stop_rule_fired": "target_score_reached",  # TODO: match api.py field
            "hyperparameters": {
                "tau": tau,
                "call_budget": call_budget,
                "target_score": target_score,
                "intent_floor": 0.80,
                "n_initial_points": 3,
            },
            "candidates": [
                {"iteration": 1, "source": "Bayesian", "strategy": "Zero-Shot", "pattern": "Zero-Shot", "tokens": 38, "score": 66.0, "similarity": 0.92, "status": "new_best", "selected": False},
                {"iteration": 2, "source": "Bayesian", "strategy": "CoT", "pattern": "CoT", "tokens": 52, "score": 73.5, "similarity": 0.89, "status": "new_best", "selected": False},
                {"iteration": 3, "source": "Bayesian", "strategy": "Zero-Shot", "pattern": "Zero-Shot", "tokens": 41, "score": 69.0, "similarity": 0.91, "status": "not_better", "selected": False},
                {"iteration": 4, "source": "Refinement", "strategy": "Constraint+Format", "pattern": "CoT", "tokens": 64, "score": 79.0, "similarity": 0.88, "status": "new_best", "selected": False},
                {"iteration": 5, "source": "Refinement", "strategy": "Schema+Clarity", "pattern": "CoT", "tokens": 71, "score": 84.5, "similarity": 0.87, "status": "new_best", "selected": True},
            ],
            "refinement_rounds": [
                {
                    "round": 1,
                    "critic_feedback": "Missing explicit constraints on length and tone (text feedback, not model gradients).",
                    "removed_text": "Tell me about",
                    "added_text": "Role: Expert assistant. Constraints: Be concise, factual, and structured.",
                    "score_before": 73.5,
                    "score_after": 79.0,
                },
                {
                    "round": 2,
                    "critic_feedback": "Output format is unspecified; add numbered list schema (text feedback, not model gradients).",
                    "removed_text": "",
                    "added_text": "Output Format: Return a numbered list with a 1-sentence summary.",
                    "score_before": 79.0,
                    "score_after": 84.5,
                },
            ],
            "estimated_optimization_cost_wh": 0.42,  # TODO: match api.py field
        }
    # TODO: verify payload keys against api.py OptimizeRequest
    return _post(
        "/optimize",
        {
            "prompt": prompt,
            "target_llm": target_llm,
            "task_category": task_category,
            "tau": tau,
            "call_budget": call_budget,
            "target_score": target_score,
            "examples": examples,
        },
    )


def generate_response(prompt: str, provider: str = "GPT") -> Dict[str, Any]:
    """POST /generate -> LLM response with simulated fallback."""
    if USE_MOCKS:
        return {
            "provider": provider,
            "simulated": True,
            "response": f"[Simulated {provider} output]\n1. Clear structured response to: {prompt[:80]}...",
            "tokens_used": 145,
            "estimated_energy_wh": 0.18,  # TODO: match api.py field
        }
    # TODO: verify payload keys against api.py GenerateRequest
    return _post("/generate", {"prompt": prompt, "provider": provider})


def evaluate_responses(
    original_prompt: str,
    optimized_prompt: str,
    original_response: str,
    optimized_response: str,
) -> Dict[str, Any]:
    """POST /evaluate -> embedding similarity + structural comparison."""
    if USE_MOCKS:
        return {
            "semantic_similarity": 0.89,
            "original_structure_score": 54.0,
            "optimized_structure_score": 88.0,
            "improvement_pct": 62.9,
            "estimated_net_energy_saving_wh": 0.11,  # TODO: includes optimization cost
        }
    # TODO: verify payload keys against api.py EvaluateRequest
    return _post(
        "/evaluate",
        {
            "original_prompt": original_prompt,
            "optimized_prompt": optimized_prompt,
            "original_response": original_response,
            "optimized_response": optimized_response,
        },
    )


def submit_feedback(prompt_id: int, rating: int, comment: str) -> Dict[str, Any]:
    """POST /feedback -> store rating + comment in SQLite."""
    if USE_MOCKS:
        return {"status": "saved", "prompt_id": prompt_id, "rating": rating}
    # TODO: verify payload keys against api.py FeedbackRequest
    return _post("/feedback", {"prompt_id": prompt_id, "rating": rating, "comment": comment})


@st.cache_data(ttl=30)
def get_history(limit: int = 25) -> List[Dict[str, Any]]:
    """GET /history -> past runs from SQLite."""
    if USE_MOCKS:
        return [
            {
                "id": 1,
                "prompt_text": "Explain quantum computing to a beginner.",
                "initial_score": 58.0,
                "final_score": 84.5,
                "grade": "B",
                "target_llm": "GPT",
                "created_at": "2026-12-06 16:45:00",
            }
        ]
    # TODO: verify response shape against api.py
    return _get("/history", params={"limit": limit})
