import json
import hmac
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from .connection import SessionLocal
from .init_db import init_db
from .models import (
    PromptRecord,
    OptimizedPromptRecord,
    ResponseRecord,
    FeedbackRecord,
    UserRecord,
    SessionRecord,
    UserApiKeyRecord,
)

DEFAULT_SESSION_TTL_HOURS = 24 * 7


def save_prompt_analysis(
    prompt_text: str,
    analysis: Dict[str, Any],
    score_data: Dict[str, Any],
    weaknesses: List[str],
    user_id: Optional[int] = None,
    prompt_name: Optional[str] = None,
) -> PromptRecord:
    init_db()
    cleaned_name = (prompt_name or "").strip() or None
    if cleaned_name and len(cleaned_name) > 200:
        cleaned_name = cleaned_name[:200]
    with SessionLocal() as db:
        metrics = analysis.get("metrics", {})
        record = PromptRecord(
            user_id=user_id,
            prompt_name=cleaned_name,
            prompt_text=prompt_text,
            clarity=metrics.get("clarity", 0.0),
            context=metrics.get("context", 0.0),
            specificity=metrics.get("specificity", 0.0),
            intent=metrics.get("intent", 0.0),
            constraints=metrics.get("constraints", 0.0),
            output_format=metrics.get("output_format", 0.0),
            examples=metrics.get("examples", 0.0),
            overall_score=score_data.get("score", 0.0),
            grade=score_data.get("grade", "F"),
            weaknesses_json=json.dumps(weaknesses),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record


def save_optimization_result(prompt_id: int, opt_result: Dict[str, Any]) -> OptimizedPromptRecord:
    init_db()
    with SessionLocal() as db:
        record = OptimizedPromptRecord(
            prompt_id=prompt_id,
            optimized_text=opt_result.get("optimized_prompt", ""),
            prompting_technique=opt_result.get("prompting_technique", "Zero-Shot"),
            optimized_score=opt_result.get("optimized_score", 0.0) or 0.0,
            iterations=opt_result.get("iterations", 0),
            candidates_tested=opt_result.get("candidates_tested", 0),
            history_json=json.dumps(opt_result.get("optimization_history", [])),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record


def save_response_evaluation(
    prompt_id: int,
    model_name: str,
    orig_resp: str,
    opt_resp: str,
    eval_data: Dict[str, Any],
) -> ResponseRecord:
    init_db()
    with SessionLocal() as db:
        metrics = eval_data.get("metrics", {})
        record = ResponseRecord(
            prompt_id=prompt_id,
            model_name=model_name,
            original_response=orig_resp,
            optimized_response=opt_resp,
            relevance=metrics.get("relevance", 0.0),
            accuracy=metrics.get("accuracy", 0.0),
            completeness=metrics.get("completeness", 0.0),
            coherence=metrics.get("coherence", 0.0),
            helpfulness=metrics.get("helpfulness", 0.0),
            semantic_similarity=metrics.get("semantic_similarity", 0.0),
            overall_score=eval_data.get("overall_score", 0.0),
            improvement=eval_data.get("improvement", 0.0),
            better_response=eval_data.get("better_response", "optimized"),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record


def save_user_feedback(prompt_id: Optional[int], rating: int, comments: str) -> FeedbackRecord:
    init_db()
    with SessionLocal() as db:
        record = FeedbackRecord(prompt_id=prompt_id, rating=rating, comments=comments)
        db.add(record)
        db.commit()
        db.refresh(record)
        return record


def get_prompt_by_id(prompt_id: int) -> Optional[PromptRecord]:
    init_db()
    with SessionLocal() as db:
        return db.query(PromptRecord).filter(PromptRecord.id == prompt_id).first()


def get_history_records(limit: int = 50, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    init_db()
    with SessionLocal() as db:
        query = db.query(PromptRecord)
        if user_id is not None:
            query = query.filter(PromptRecord.user_id == user_id)
        prompts = query.order_by(PromptRecord.created_at.desc()).limit(limit).all()
        history = []
        for p in prompts:
            p_data = p.to_dict()
            p_data["optimizations"] = [o.to_dict() for o in p.optimized_prompts]
            p_data["responses"] = [r.to_dict() for r in p.responses]
            p_data["feedbacks"] = [f.to_dict() for f in p.feedbacks]
            history.append(p_data)
        return history


# --- AUTHENTICATION REPOSITORY ---

def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_val = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_val.encode("utf-8"), 100_000).hex()
    return f"{salt_val}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_val, _ = stored_hash.split("$", 1)
    except ValueError:
        return False
    expected = hash_password(password, salt=salt_val)
    return hmac.compare_digest(expected, stored_hash)


def create_user(full_name: str, email: str, password: str) -> UserRecord:
    init_db()
    clean_email = email.strip().lower()
    with SessionLocal() as db:
        existing = db.query(UserRecord).filter(UserRecord.email == clean_email).first()
        if existing is not None:
            raise ValueError("An account with this email already exists.")
        user = UserRecord(
            full_name=full_name.strip(),
            email=clean_email,
            password_hash=hash_password(password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


def authenticate_user(email: str, password: str) -> Optional[UserRecord]:
    init_db()
    clean_email = email.strip().lower()
    with SessionLocal() as db:
        user = db.query(UserRecord).filter(UserRecord.email == clean_email).first()
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user


def create_session(user_id: int, ttl_hours: int = DEFAULT_SESSION_TTL_HOURS) -> str:
    init_db()
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=ttl_hours)
    with SessionLocal() as db:
        sess = SessionRecord(user_id=user_id, token=token, expires_at=expires_at)
        db.add(sess)
        db.commit()
    return token


def get_user_by_token(token: str) -> Optional[UserRecord]:
    if not token:
        return None
    init_db()
    with SessionLocal() as db:
        sess = db.query(SessionRecord).filter(SessionRecord.token == token).first()
        if sess is None:
            return None
        if sess.expires_at is not None and sess.expires_at < datetime.utcnow():
            db.delete(sess)
            db.commit()
            return None
        return db.query(UserRecord).filter(UserRecord.id == sess.user_id).first()


def delete_session(token: str) -> bool:
    if not token:
        return False
    init_db()
    with SessionLocal() as db:
        deleted = db.query(SessionRecord).filter(SessionRecord.token == token).delete()
        db.commit()
        return deleted > 0


def update_user_profile(user_id: int, full_name: str) -> Optional[UserRecord]:
    init_db()
    with SessionLocal() as db:
        user = db.query(UserRecord).filter(UserRecord.id == user_id).first()
        if user is None:
            return None
        user.full_name = full_name.strip()
        db.commit()
        db.refresh(user)
        return user


def change_user_password(user_id: int, current_password: str, new_password: str) -> bool:
    init_db()
    with SessionLocal() as db:
        user = db.query(UserRecord).filter(UserRecord.id == user_id).first()
        if user is None or not verify_password(current_password, user.password_hash):
            return False
        user.password_hash = hash_password(new_password)
        db.commit()
        return True


SUPPORTED_API_KEY_PROVIDERS = ("openai", "gemini", "anthropic", "groq")


def get_user_api_key_status(user_id: int) -> Dict[str, bool]:
    """Return boolean map of which providers have an encrypted key saved for user_id."""
    init_db()
    with SessionLocal() as db:
        rows = (
            db.query(UserApiKeyRecord.provider)
            .filter(UserApiKeyRecord.user_id == user_id)
            .all()
        )
        saved = {r[0] for r in rows}
        return {p: (p in saved) for p in SUPPORTED_API_KEY_PROVIDERS}


def get_user_api_key_record(user_id: int, provider: str) -> Optional[Dict[str, Any]]:
    """Return metadata + encrypted_key for (user_id, provider), or None."""
    init_db()
    with SessionLocal() as db:
        rec = (
            db.query(UserApiKeyRecord)
            .filter(UserApiKeyRecord.user_id == user_id, UserApiKeyRecord.provider == provider)
            .first()
        )
        if rec is None:
            return None
        return {
            "encrypted_key": rec.encrypted_key,
            "is_verified": bool(getattr(rec, "is_verified", False)),
            "verified_at": rec.verified_at.isoformat() if getattr(rec, "verified_at", None) else None,
        }


def get_user_encrypted_api_key(user_id: int, provider: str) -> Optional[str]:
    """Return the stored encrypted_key ciphertext for (user_id, provider), or None."""
    rec = get_user_api_key_record(user_id, provider)
    return rec["encrypted_key"] if rec else None


def set_user_api_key_verification(user_id: int, provider: str, is_verified: bool) -> None:
    """Update verification status and timestamp for an existing saved key."""
    init_db()
    with SessionLocal() as db:
        rec = (
            db.query(UserApiKeyRecord)
            .filter(UserApiKeyRecord.user_id == user_id, UserApiKeyRecord.provider == provider)
            .first()
        )
        if rec is not None:
            rec.is_verified = bool(is_verified)
            rec.verified_at = datetime.utcnow() if is_verified else None
            db.commit()


def upsert_user_api_key(user_id: int, provider: str, encrypted_key: str, is_verified: bool = False) -> None:
    """Insert or update the encrypted API key for (user_id, provider)."""
    init_db()
    with SessionLocal() as db:
        rec = (
            db.query(UserApiKeyRecord)
            .filter(UserApiKeyRecord.user_id == user_id, UserApiKeyRecord.provider == provider)
            .first()
        )
        now = datetime.utcnow()
        if rec is None:
            rec = UserApiKeyRecord(
                user_id=user_id,
                provider=provider,
                encrypted_key=encrypted_key,
                is_verified=bool(is_verified),
                verified_at=now if is_verified else None,
                updated_at=now,
            )
            db.add(rec)
        else:
            rec.encrypted_key = encrypted_key
            rec.is_verified = bool(is_verified)
            rec.verified_at = now if is_verified else None
            rec.updated_at = now
        db.commit()


def delete_user_api_key(user_id: int, provider: str) -> bool:
    """Delete the saved encrypted API key for (user_id, provider)."""
    init_db()
    with SessionLocal() as db:
        deleted = (
            db.query(UserApiKeyRecord)
            .filter(UserApiKeyRecord.user_id == user_id, UserApiKeyRecord.provider == provider)
            .delete()
        )
        db.commit()
        return deleted > 0


def delete_prompt_record(prompt_id: int, user_id: int) -> bool:
    """Delete a PromptRecord owned by user_id (cascades to its child records)."""
    init_db()
    with SessionLocal() as db:
        rec = (
            db.query(PromptRecord)
            .filter(PromptRecord.id == prompt_id, PromptRecord.user_id == user_id)
            .first()
        )
        if rec is None:
            return False
        db.delete(rec)
        db.commit()
        return True
