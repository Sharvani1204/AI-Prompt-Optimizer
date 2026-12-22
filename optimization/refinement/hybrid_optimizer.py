import logging
import re
from typing import Any, Callable, Dict, List, Optional
from optimization.analysis import analyze_prompt, calculate_prompt_score, detect_weaknesses
from optimization.bayesian_search.search import run_bayesian_search
from optimization.candidate_generation.generator import generate_candidates
from optimization.llm_rewriter.rewriter import rewrite_prompt_candidates
from .gradient_refinement import gradient_inspired_refinement
from .hyperparameters import MAX_ITERATIONS, QUALITY_THRESHOLD
from .pattern_selector import apply_pattern_and_llm_adaptation, select_prompt_pattern

logger = logging.getLogger(__name__)


_AUDIENCE_RE = re.compile(
    r"\bfor\s+(?:a\s+|an\s+)?(peer\s+engineers?|beginners?|experts?|novices?|executives?|children|kids|students|senior\s+engineers?|developers?)\b",
    re.IGNORECASE,
)
_BREVITY_ORIG_RE = re.compile(
    r"\b(quick recap|brief|concise|short summary|in a nutshell|important topics only)\b",
    re.IGNORECASE,
)
_LENGTHY_CAND_RE = re.compile(
    r"\b(exhaustive|lengthy|comprehensive treatise|in-depth\s+\d{3,4}|2000[- ]word|1000\+?[- ]word)\b",
    re.IGNORECASE,
)
_STOPWORDS = {
    "what", "when", "where", "which", "with", "that", "this", "from", "your", "have",
    "help", "cover", "only", "must", "quick", "recap", "important", "topics", "explain",
    "about", "into", "using", "make", "give", "some", "more", "very", "just",
}


def preserves_intent(original_prompt: str, candidate_prompt: str) -> bool:
    """Lightweight deterministic guardrail to reject candidates that invent an audience or contradict brevity/subject."""
    orig = (original_prompt or "").strip()
    cand = (candidate_prompt or "").strip()
    if not cand:
        return False
    if cand == orig:
        return True

    # 1. Prevent invented target audience (ignores instructional 'Act as ...' roles)
    orig_audiences = {m.lower() for m in _AUDIENCE_RE.findall(orig)}
    cand_audiences = {m.lower() for m in _AUDIENCE_RE.findall(cand)}
    if cand_audiences - orig_audiences:
        return False

    # 2. Preserve explicit brevity requirements
    if _BREVITY_ORIG_RE.search(orig) and _LENGTHY_CAND_RE.search(cand):
        return False

    # 3. Preserve core subject tokens when present
    orig_tokens = {t for t in re.findall(r"[a-z]{4,}", orig.lower()) if t not in _STOPWORDS}
    if orig_tokens:
        cand_low = cand.lower()
        if not any(tok in cand_low for tok in orig_tokens):
            return False

    return True


def _deduplicate_lines(text: str) -> str:
    """Remove duplicate non-empty instruction lines while preserving order and formatting."""
    seen: set[str] = set()
    out: List[str] = []
    for line in (text or "").splitlines():
        norm = " ".join(line.strip().lower().split())
        if not norm:
            if out and out[-1] != "":
                out.append("")
            continue
        if norm in seen:
            continue
        seen.add(norm)
        out.append(line)
    return "\n".join(out).strip()


class HybridPromptOptimizer:
    """
    Hybrid Optimization Engine:
    1. Threshold check (score > 70.0 -> optimization not required)
    2. Candidate generation (heuristic + optional LLM rewriter)
    3. Bayesian Search over candidates using Member 1's scoring function
    4. Gradient-inspired textual refinement (iterative heuristic text adjustments)
    5. Final Member 1 re-analysis & honest threshold reporting
    """

    def __init__(
        self,
        quality_threshold: float = QUALITY_THRESHOLD,
        max_iterations: int = MAX_ITERATIONS,
    ):
        self.quality_threshold = float(quality_threshold)
        self.max_iterations = int(max_iterations)

    def optimize(
        self,
        prompt: str,
        task: str = "General",
        llm_provider_fn: Optional[Callable[[str], str]] = None,
        target_llm: str = "Gemini",
    ) -> Dict[str, Any]:
        if not prompt or not prompt.strip():
            raise ValueError("Original prompt cannot be empty.")

        orig_analysis = analyze_prompt(prompt)
        orig_score_data = calculate_prompt_score(orig_analysis)
        orig_score = float(orig_score_data["score"])
        weaknesses = detect_weaknesses(orig_analysis)

        pattern_info = select_prompt_pattern(
            prompt_text=prompt,
            task_category=task,
            weaknesses=weaknesses,
            target_llm=target_llm,
        )
        selected_technique = pattern_info["technique"]
        technique_rationale = pattern_info["rationale"]
        normalized_llm = pattern_info["target_llm"]

        if orig_score >= self.quality_threshold:
            return {
                "original_prompt": prompt,
                "original_score": orig_score,
                "optimized_prompt": prompt,
                "optimized_score": orig_score,
                "improvement": 0.0,
                "optimization_required": False,
                "threshold_met": True,
                "status_message": f"Original prompt already meets quality threshold ({orig_score:.1f} >= {self.quality_threshold:.1f}).",
                "prompting_technique": selected_technique,
                "technique_rationale": technique_rationale,
                "target_llm": normalized_llm,
                "llm_rewriter_used": False,
                "selected_candidate_source": "original",
                "selected_candidate_origin": "original",
                "iterations": 0,
                "candidates_tested": 0,
                "optimization_history": [],
                "improved": False,
            }

        def evaluator_fn(candidate_prompt: str) -> float:
            a = analyze_prompt(candidate_prompt)
            return float(calculate_prompt_score(a)["score"])

        # A. Combine pattern-adapted candidate + heuristic candidates + optional LLM rewriter candidates
        candidates = generate_candidates(prompt, weaknesses)
        candidate_sources: Dict[str, str] = {c: "heuristic" for c in candidates}

        adapted_candidate = apply_pattern_and_llm_adaptation(
            prompt_text=prompt,
            technique=selected_technique,
            task_category=task,
            target_llm=normalized_llm,
        )
        if adapted_candidate not in candidates:
            candidates.insert(0, adapted_candidate)
            candidate_sources[adapted_candidate] = "adapted_pattern"

        llm_candidates = rewrite_prompt_candidates(
            original_prompt=prompt,
            weaknesses=weaknesses,
            task=task,
            provider_fn=llm_provider_fn,
            prompting_technique=selected_technique,
            target_llm=normalized_llm,
        )
        llm_rewriter_used = False
        provider_rewrite = None
        provider_rewrite_score = None
        for lc in llm_candidates:
            if lc.prompt not in candidates:
                candidates.append(lc.prompt)
                candidate_sources[lc.prompt] = "llm"
                llm_rewriter_used = True
            lc_score = float(evaluator_fn(lc.prompt))
            if provider_rewrite_score is None or lc_score > provider_rewrite_score:
                provider_rewrite = lc.prompt
                provider_rewrite_score = lc_score

        # Filter candidates through intent-preservation guardrail; always retain original prompt as fallback
        candidates = [c for c in candidates if preserves_intent(prompt, c)]
        if prompt.strip() not in candidates:
            candidates.insert(0, prompt.strip())
            candidate_sources[prompt.strip()] = "heuristic"

        # B. Bayesian Search
        best_candidate, bayesian_score, search_meta = run_bayesian_search(
            candidates=candidates,
            evaluator=evaluator_fn,
            max_iterations=min(10, max(1, self.max_iterations // 2)),
            quality_threshold=self.quality_threshold,
        )

        # C. Gradient-inspired textual refinement
        refined_prompt, refined_score = gradient_inspired_refinement(
            prompt=best_candidate,
            current_score=bayesian_score,
            weaknesses=weaknesses,
            evaluator=evaluator_fn,
            max_iters=min(10, max(1, self.max_iterations // 2)),
            threshold=self.quality_threshold,
        )

        # Retain whichever candidate achieved the higher score, then compare against deduplicated version
        origin_source = candidate_sources.get(best_candidate, "heuristic")
        if refined_score > bayesian_score and refined_prompt != best_candidate:
            raw_final = refined_prompt
            final_source = "gradient_refined"
        else:
            raw_final = best_candidate
            final_source = origin_source

        raw_score = float(evaluator_fn(raw_final))

        # Provider-aware preference: if a valid LLM candidate is within 2.0 points of the top score, prefer it
        if llm_candidates and final_source != "llm":
            best_llm_prompt: Optional[str] = None
            best_llm_score = -float("inf")
            for lc in llm_candidates:
                cand_txt = (lc.prompt or "").strip()
                if not cand_txt or not preserves_intent(prompt, cand_txt):
                    continue
                try:
                    sc = float(evaluator_fn(cand_txt))
                except Exception:
                    continue
                if sc > best_llm_score:
                    best_llm_score = sc
                    best_llm_prompt = cand_txt
            if best_llm_prompt is not None and best_llm_score >= (raw_score - 2.0):
                raw_final = best_llm_prompt
                raw_score = best_llm_score
                final_source = "llm"
                origin_source = "llm"

        dedup_final = _deduplicate_lines(raw_final)
        dedup_score = float(evaluator_fn(dedup_final)) if dedup_final != raw_final else raw_score

        if dedup_score > raw_score:
            final_prompt = dedup_final
            final_score = dedup_score
        else:
            final_prompt = raw_final
            final_score = raw_score

        # D. Final metrics calculated directly from selected candidate's evaluated score
        improvement = round(final_score - orig_score, 2)
        threshold_met = final_score > self.quality_threshold

        if threshold_met:
            status_msg = f"Optimization succeeded: score improved from {orig_score:.1f} to {final_score:.1f}."
        else:
            status_msg = f"Optimized score ({final_score:.1f}) has not exceeded quality threshold ({self.quality_threshold:.1f})."

        return {
            "original_prompt": prompt,
            "original_score": orig_score,
            "optimized_prompt": final_prompt,
            "optimized_score": final_score,
            "improvement": improvement,
            "optimization_required": True,
            "threshold_met": threshold_met,
            "status_message": status_msg,
            "prompting_technique": selected_technique,
            "technique_rationale": technique_rationale,
            "target_llm": normalized_llm,
            "llm_rewriter_used": llm_rewriter_used,
            "provider_rewrite": provider_rewrite,
            "provider_rewrite_score": provider_rewrite_score,
            "selected_candidate_source": final_source,
            "selected_candidate_origin": origin_source,
            "iterations": search_meta.get("iterations", 0),
            "candidates_tested": search_meta.get("evaluated_candidates", 0),
            "optimization_history": search_meta.get("history", []),
            "improved": final_score > orig_score,
        }
