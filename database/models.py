import json
from datetime import datetime
from typing import Dict, Any
from sqlalchemy import Boolean, Column, Integer, String, Float, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .connection import Base


class PromptRecord(Base):
    __tablename__ = "prompts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    prompt_name = Column(String(200), nullable=True)
    prompt_text = Column(Text, nullable=False)
    clarity = Column(Float, default=0.0)
    context = Column(Float, default=0.0)
    specificity = Column(Float, default=0.0)
    intent = Column(Float, default=0.0)
    constraints = Column(Float, default=0.0)
    output_format = Column(Float, default=0.0)
    examples = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    grade = Column(String(10), default="F")
    weaknesses_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)

    optimized_prompts = relationship("OptimizedPromptRecord", back_populates="prompt", cascade="all, delete-orphan")
    responses = relationship("ResponseRecord", back_populates="prompt", cascade="all, delete-orphan")
    feedbacks = relationship("FeedbackRecord", back_populates="prompt", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "prompt_name": self.prompt_name,
            "prompt_text": self.prompt_text,
            "metrics": {
                "clarity": self.clarity,
                "context": self.context,
                "specificity": self.specificity,
                "intent": self.intent,
                "constraints": self.constraints,
                "output_format": self.output_format,
                "examples": self.examples,
            },
            "overall_score": self.overall_score,
            "grade": self.grade,
            "weaknesses": json.loads(self.weaknesses_json) if self.weaknesses_json else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class OptimizedPromptRecord(Base):
    __tablename__ = "optimized_prompts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=False)
    optimized_text = Column(Text, nullable=False)
    prompting_technique = Column(String(50), default="Zero-Shot")
    optimized_score = Column(Float, default=0.0)
    iterations = Column(Integer, default=0)
    candidates_tested = Column(Integer, default=0)
    history_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("PromptRecord", back_populates="optimized_prompts")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "prompt_id": self.prompt_id,
            "optimized_text": self.optimized_text,
            "prompting_technique": self.prompting_technique,
            "optimized_score": self.optimized_score,
            "iterations": self.iterations,
            "candidates_tested": self.candidates_tested,
            "history": json.loads(self.history_json) if self.history_json else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ResponseRecord(Base):
    __tablename__ = "responses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=False)
    model_name = Column(String(50), default="Simulated-LLM")
    original_response = Column(Text, nullable=False)
    optimized_response = Column(Text, nullable=False)
    relevance = Column(Float, default=0.0)
    accuracy = Column(Float, default=0.0)
    completeness = Column(Float, default=0.0)
    coherence = Column(Float, default=0.0)
    helpfulness = Column(Float, default=0.0)
    semantic_similarity = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    improvement = Column(Float, default=0.0)
    better_response = Column(String(20), default="optimized")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("PromptRecord", back_populates="responses")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "prompt_id": self.prompt_id,
            "model_name": self.model_name,
            "original_response": self.original_response,
            "optimized_response": self.optimized_response,
            "metrics": {
                "relevance": self.relevance,
                "accuracy": self.accuracy,
                "completeness": self.completeness,
                "coherence": self.coherence,
                "helpfulness": self.helpfulness,
                "semantic_similarity": self.semantic_similarity,
            },
            "overall_score": self.overall_score,
            "improvement": self.improvement,
            "better_response": self.better_response,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FeedbackRecord(Base):
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=True)
    rating = Column(Integer, nullable=False)
    comments = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("PromptRecord", back_populates="feedbacks")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "prompt_id": self.prompt_id,
            "rating": self.rating,
            "comments": self.comments,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class UserRecord(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SessionRecord(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(128), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserApiKeyRecord(Base):
    __tablename__ = "user_api_keys"
    __table_args__ = (UniqueConstraint("user_id", "provider", name="uq_user_provider_api_key"),)

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(String(32), nullable=False)
    encrypted_key = Column(Text, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    verified_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
