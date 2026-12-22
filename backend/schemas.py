from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    prompt: str = Field(..., description="Raw prompt text to analyze", min_length=1)
    prompt_name: Optional[str] = Field(None, max_length=200, description="Optional prompt metadata name")


class AnalyzeResponse(BaseModel):
    prompt_id: Optional[int] = None
    prompt: str
    metrics: Dict[str, float]
    overall_score: float
    grade: str
    weaknesses: List[str]


class OptimizeRequest(BaseModel):
    prompt: str = Field(..., description="Prompt to optimize", min_length=1)
    prompt_id: Optional[int] = Field(None, description="Optional DB ID of the analyzed prompt")
    provider: str = Field("gemini", description="Target LLM provider (gemini, openai, anthropic, groq)")
    model_name: Optional[str] = Field(None, description="Optional target LLM model name")
    task: str = Field("General", description="Intended task category")
    quality_threshold: float = Field(70.0, ge=0.0, le=100.0, description="Target score threshold (default 70.0)")
    max_iterations: int = Field(20, ge=1, le=50, description="Max optimization iterations")


class OptimizeResponse(BaseModel):
    prompt_id: Optional[int]
    original_prompt: str
    original_score: float
    optimized_prompt: str
    optimized_score: float
    improvement: float = 0.0
    optimization_required: bool = True
    threshold_met: bool = False
    status_message: str = ""
    llm_rewriter_used: bool = False
    provider_rewrite: Optional[str] = None
    provider_rewrite_score: Optional[float] = None
    selected_candidate_source: str = ""
    selected_candidate_origin: str = ""
    prompting_technique: str
    technique_rationale: str = ""
    target_llm: str = "Gemini"
    iterations: int
    candidates_tested: int
    optimization_history: List[Dict[str, Any]]
    improved: bool


class GenerateRequest(BaseModel):
    prompt: str = Field(..., description="Prompt sent to LLM", min_length=1)
    model_name: str = Field("gpt-4o", description="Target model (e.g. gpt-4o, gemini-1.5-pro, claude-3.5-sonnet, llama-3)")
    is_optimized: bool = Field(False, description="Whether this prompt is the optimized version")


class GenerateResponse(BaseModel):
    provider: str
    model_name: str
    is_optimized: bool
    is_simulated: bool
    response_text: str
    latency_ms: Optional[float] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


class EvaluateRequest(BaseModel):
    prompt_id: Optional[int] = Field(None, description="Optional associated prompt ID")
    model_name: str = Field("gpt-4o", description="Model used for generation")
    original_response: str = Field(..., description="Output from original prompt")
    optimized_response: str = Field(..., description="Output from optimized prompt")
    original_prompt: Optional[str] = Field(None, description="Optional original prompt for intent-aware evaluation")


class EvaluateResponse(BaseModel):
    prompt_id: Optional[int]
    model_name: str
    metrics: Dict[str, float]
    overall_score: float
    improvement: float
    better_response: str


class FeedbackRequest(BaseModel):
    prompt_id: Optional[int] = Field(None, description="Associated prompt ID")
    rating: int = Field(..., ge=1, le=5, description="1 to 5 star rating")
    comments: Optional[str] = Field("", description="User feedback notes")


class FeedbackResponse(BaseModel):
    id: int
    prompt_id: Optional[int]
    rating: int
    comments: str
    status: str


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, description="User full name")
    email: str = Field(..., min_length=3, description="User email address")
    password: str = Field(..., min_length=6, description="Password (6+ characters)")


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, description="User email address")
    password: str = Field(..., min_length=1, description="User password")


class UserProfile(BaseModel):
    id: int
    full_name: str
    email: str
    created_at: Optional[str] = None


class AuthResponse(BaseModel):
    user: UserProfile
    token: str


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=1, description="Updated full name")


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=6, description="New password (6+ characters)")
