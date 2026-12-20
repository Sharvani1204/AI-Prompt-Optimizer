import logging
from typing import Callable, Optional
from optimization.analysis import analyze_prompt, calculate_prompt_score
from backend.providers import ProviderResult, get_provider

logger = logging.getLogger("PromptOpt.API")


def create_member1_evaluator() -> Callable[[str], float]:
    """Creates a callback for PromptOptimizer using Member 1's heuristic scoring."""
    def evaluator_fn(test_prompt: str) -> float:
        try:
            analysis = analyze_prompt(test_prompt)
            score_data = calculate_prompt_score(analysis)
            return float(score_data["score"])
        except Exception as e:
            logger.warning(f"Member 1 evaluation error during search: {e}")
            return 0.0
    return evaluator_fn


def generate_llm_response_with_meta(
    prompt: str,
    model_name: str,
    is_optimized: bool,
    api_key: Optional[str] = None,
) -> ProviderResult:
    """
    Dispatches to the configured LLM provider.
    - If configured: calls live provider; on failure returns error without silent simulation.
    - If not configured: returns explicit simulated fallback (is_simulated=True).
    """
    provider = get_provider(model_name=model_name, api_key=api_key)
    if provider.is_configured():
        return provider.generate(prompt=prompt, model_name=model_name)

    if is_optimized:
        sim_text = (
            f"### Executive Overview & Technical Specifications\n\n"
            f"Based on the structured requirements provided in your optimized query, here is the comprehensive breakdown:\n\n"
            f"#### 1. Core Principles & Architecture\n"
            f"- **Systematic Execution**: Addressing the core objective with high specificity and depth.\n"
            f"- **Contextual Anchoring**: Incorporating domain constraints and targeted problem framing.\n\n"
            f"*[Simulated {model_name} response — no API key configured]*"
        )
    else:
        sim_text = (
            f"Machine learning and AI concepts generally involve training algorithms on data to make predictions. "
            f"Let me know if you need more details on this topic.\n\n"
            f"*[Simulated {model_name} response — no API key configured]*"
        )

    return ProviderResult(
        provider=provider.provider_name,
        model_name=model_name,
        text=sim_text,
        is_simulated=True,
    )


def generate_llm_response(
    prompt: str,
    model_name: str,
    is_optimized: bool,
    api_key: Optional[str] = None,
) -> str:
    res = generate_llm_response_with_meta(prompt, model_name, is_optimized, api_key=api_key)
    if res.error:
        raise RuntimeError(res.error)
    return res.text
