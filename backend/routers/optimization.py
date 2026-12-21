import logging
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Request
import database as db
from database.models import PromptRecord
from optimization.analysis import analyze_prompt, calculate_prompt_score, detect_weaknesses
from optimization.evaluation import evaluate_response
from optimization.refinement import HybridPromptOptimizer
from backend.crypto import decrypt_secret
from backend.providers import get_provider
from backend.providers.factory import resolve_model_provider
from backend.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    EvaluateRequest,
    EvaluateResponse,
    FeedbackRequest,
    FeedbackResponse,
    GenerateRequest,
    GenerateResponse,
    OptimizeRequest,
    OptimizeResponse,
)
from backend.security import enforce_guest_rate_limit, get_current_user, get_optional_user
from backend.services import generate_llm_response_with_meta

logger = logging.getLogger("PromptOpt.Optimization")
router = APIRouter(tags=["Prompt Optimization"])


def _resolve_provider_key(provider_name: str, header_key: Optional[str], current_user) -> Optional[str]:
    """Use X-LLM-API-Key header if provided; else decrypt user's saved DB key in memory."""
    if header_key and header_key.strip():
        return header_key.strip()
    if current_user is not None:
        encrypted = db.get_user_encrypted_api_key(current_user.id, provider_name)
        if encrypted:
            return decrypt_secret(encrypted)
    return None


_PROVIDER_ALIASES = {
    "gemini": "gemini",
    "openai": "openai",
    "gpt": "openai",
    "anthropic": "anthropic",
    "claude": "anthropic",
    "groq": "groq",
    "llama": "groq",
}

_PROVIDER_DEFAULTS = {
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-4o",
    "anthropic": "claude-sonnet-5",
    "groq": "openai/gpt-oss-20b",
}


def _normalize_and_validate_provider(provider: str) -> str:
    norm = _PROVIDER_ALIASES.get((provider or "").strip().lower())
    if not norm:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported provider '{provider}'. Expected one of: gemini, openai, anthropic, groq.",
        )
    return norm


def _model_to_provider_name(model_name: str) -> Optional[str]:
    return resolve_model_provider(model_name)


def _verify_prompt_ownership(prompt_id: int, current_user) -> PromptRecord:
    record = db.get_prompt_by_id(prompt_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Prompt #{prompt_id} not found.")
    if record.user_id is not None:
        if current_user is None or record.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to access this prompt.")
    return record


@router.get("/health", tags=["Health"])
def health():
    from sqlalchemy import text
    with db.engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "service": "PromptOpt API",
        "version": "1.0.0",
        "database": "connected",
        "providers": {
            "openai": get_provider("gpt-4o").is_configured(),
            "gemini": get_provider("gemini-1.5-pro").is_configured(),
            "anthropic": get_provider("claude-sonnet-5").is_configured(),
            "groq": get_provider("openai/gpt-oss-20b").is_configured(),
        },
        "member_modules": {
            "member1": "active",
            "member2": "active",
            "member3": "active",
        },
    }


@router.post("/analyze", response_model=AnalyzeResponse, tags=["Prompt Analysis"])
def analyze_endpoint(request: AnalyzeRequest, current_user=Depends(get_optional_user)):
    try:
        analysis = analyze_prompt(request.prompt)
        score_data = calculate_prompt_score(analysis)
        weaknesses = detect_weaknesses(analysis)

        prompt_id: Optional[int] = None
        if current_user is not None:
            record = db.save_prompt_analysis(
                prompt_text=request.prompt,
                analysis=analysis,
                score_data=score_data,
                weaknesses=weaknesses,
                user_id=current_user.id,
                prompt_name=request.prompt_name,
            )
            prompt_id = record.id

        return AnalyzeResponse(
            prompt_id=prompt_id,
            prompt=request.prompt,
            metrics=analysis["metrics"],
            overall_score=score_data["score"],
            grade=score_data["grade"],
            weaknesses=weaknesses,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error in /analyze: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/optimize", response_model=OptimizeResponse, tags=["Prompt Optimization"])
def optimize_endpoint(
    request: OptimizeRequest,
    current_user=Depends(get_optional_user),
    x_llm_api_key: Optional[str] = Header(default=None, alias="X-LLM-API-Key"),
):
    try:
        prompt_id: Optional[int] = request.prompt_id
        if prompt_id is not None:
            _verify_prompt_ownership(prompt_id, current_user)

        normalized_provider = _normalize_and_validate_provider(request.provider or "gemini")
        target_model = (request.model_name or "").strip() or _PROVIDER_DEFAULTS[normalized_provider]
        model_provider = _model_to_provider_name(target_model)
        if model_provider is None:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported model name '{target_model}'.",
            )
        if model_provider != normalized_provider:
            raise HTTPException(
                status_code=400,
                detail=f"Model '{target_model}' ({model_provider}) does not match provider '{normalized_provider}'.",
            )
        provider_name = normalized_provider
        per_request_key = _resolve_provider_key(provider_name, x_llm_api_key, current_user)
        provider = get_provider(target_model, api_key=per_request_key)
        llm_rewriter_used = provider.is_configured()

        def _llm_provider_fn(meta_prompt: str) -> str:
            if provider_name == "gemini":
                res = provider.generate(
                    meta_prompt,
                    model_name=target_model,
                    max_tokens=1500,
                    response_mime_type="application/json",
                )
            else:
                res = provider.generate(meta_prompt, model_name=target_model, max_tokens=1500)
            if res.error:
                raise HTTPException(status_code=502, detail=res.error)
            return res.text

        optimizer = HybridPromptOptimizer(
            quality_threshold=request.quality_threshold,
            max_iterations=request.max_iterations,
        )
        opt_result = optimizer.optimize(
            prompt=request.prompt,
            task=request.task,
            llm_provider_fn=_llm_provider_fn if llm_rewriter_used else None,
            target_llm=request.provider or target_model,
        )

        status_msg = opt_result.get("status_message", "")
        if opt_result.get("optimization_required") and not llm_rewriter_used:
            status_msg = f"{status_msg} (LLM rewriter unavailable; heuristic candidates used.)".strip()

        if prompt_id is None and current_user is not None:
            analysis = analyze_prompt(request.prompt)
            score_data = calculate_prompt_score(analysis)
            weaknesses = detect_weaknesses(analysis)
            p_rec = db.save_prompt_analysis(
                request.prompt,
                analysis,
                score_data,
                weaknesses,
                user_id=current_user.id,
            )
            prompt_id = p_rec.id

        if prompt_id is not None and opt_result.get("optimization_required"):
            db.save_optimization_result(prompt_id=prompt_id, opt_result=opt_result)

        return OptimizeResponse(
            prompt_id=prompt_id,
            original_prompt=request.prompt,
            original_score=opt_result["original_score"],
            optimized_prompt=opt_result["optimized_prompt"],
            optimized_score=opt_result["optimized_score"],
            improvement=opt_result["improvement"],
            optimization_required=opt_result["optimization_required"],
            threshold_met=opt_result["threshold_met"],
            status_message=status_msg,
            llm_rewriter_used=bool(opt_result.get("llm_rewriter_used", False)),
            provider_rewrite=opt_result.get("provider_rewrite"),
            provider_rewrite_score=opt_result.get("provider_rewrite_score"),
            selected_candidate_source=str(opt_result.get("selected_candidate_source", "")),
            selected_candidate_origin=str(opt_result.get("selected_candidate_origin", "")),
            prompting_technique=opt_result.get("prompting_technique", "Zero-Shot"),
            technique_rationale=opt_result.get("technique_rationale", ""),
            target_llm=opt_result.get("target_llm", provider_name.title()),
            iterations=opt_result.get("iterations", 0),
            candidates_tested=opt_result.get("candidates_tested", 0),
            optimization_history=opt_result.get("optimization_history", []),
            improved=opt_result.get("improved", False),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in /optimize: {e}")
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/generate", response_model=GenerateResponse, tags=["LLM Generation"])
def generate_endpoint(
    request: GenerateRequest,
    http_request: Request,
    current_user=Depends(get_optional_user),
    x_llm_api_key: Optional[str] = Header(default=None, alias="X-LLM-API-Key"),
):
    enforce_guest_rate_limit(http_request, is_authenticated=bool(current_user))
    try:
        provider_name = _model_to_provider_name(request.model_name)
        if provider_name is None:
            raise HTTPException(status_code=400, detail=f"Unsupported model name '{request.model_name}'.")
        per_request_key = _resolve_provider_key(provider_name, x_llm_api_key, current_user)
        res = generate_llm_response_with_meta(
            prompt=request.prompt,
            model_name=request.model_name,
            is_optimized=request.is_optimized,
            api_key=per_request_key,
        )
        if res.error:
            raise HTTPException(status_code=502, detail=res.error)
        return GenerateResponse(
            provider=res.provider,
            model_name=res.model_name,
            is_optimized=request.is_optimized,
            is_simulated=res.is_simulated,
            response_text=res.text,
            latency_ms=res.latency_ms,
            prompt_tokens=res.prompt_tokens,
            completion_tokens=res.completion_tokens,
            total_tokens=res.total_tokens,
        )
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error in /generate: {e}")
        raise HTTPException(status_code=500, detail=f"LLM Generation failed: {str(e)}")


@router.post("/evaluate", response_model=EvaluateResponse, tags=["Response Evaluation"])
def evaluate_endpoint(request: EvaluateRequest, current_user=Depends(get_optional_user)):
    try:
        if request.prompt_id is not None:
            _verify_prompt_ownership(request.prompt_id, current_user)

        eval_report = evaluate_response(
            original_response=request.original_response,
            optimized_response=request.optimized_response,
        )

        if request.prompt_id is not None:
            db.save_response_evaluation(
                prompt_id=request.prompt_id,
                model_name=request.model_name,
                orig_resp=request.original_response,
                opt_resp=request.optimized_response,
                eval_data=eval_report,
            )

        return EvaluateResponse(
            prompt_id=request.prompt_id,
            model_name=request.model_name,
            metrics=eval_report["metrics"],
            overall_score=eval_report["overall_score"],
            improvement=eval_report["improvement"],
            better_response=eval_report["better_response"],
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in /evaluate: {e}")
        raise HTTPException(status_code=500, detail=f"Response evaluation failed: {str(e)}")


@router.post("/feedback", response_model=FeedbackResponse, tags=["User Feedback"])
def feedback_endpoint(request: FeedbackRequest, current_user=Depends(get_current_user)):
    try:
        if request.prompt_id is not None:
            _verify_prompt_ownership(request.prompt_id, current_user)

        record = db.save_user_feedback(
            prompt_id=request.prompt_id,
            rating=request.rating,
            comments=request.comments or "",
        )
        return FeedbackResponse(
            id=record.id,
            prompt_id=record.prompt_id,
            rating=record.rating,
            comments=record.comments,
            status="feedback_recorded",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in /feedback: {e}")
        raise HTTPException(status_code=500, detail=f"Feedback submission failed: {str(e)}")


@router.get("/history", tags=["History"])
def history_endpoint(limit: int = 50, current_user=Depends(get_current_user)):
    try:
        history = db.get_history_records(
            limit=limit,
            user_id=current_user.id,
        )
        return {"count": len(history), "history": history}
    except Exception as e:
        logger.error(f"Error in /history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {str(e)}")


@router.delete("/history/{prompt_id}", tags=["History"])
def delete_history_endpoint(prompt_id: int, current_user=Depends(get_current_user)):
    """Delete a single prompt history record owned by the authenticated user."""
    _verify_prompt_ownership(prompt_id, current_user)
    deleted = db.delete_prompt_record(prompt_id=prompt_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"History record not found or not authorized.")
    return {"prompt_id": prompt_id, "deleted": True}
