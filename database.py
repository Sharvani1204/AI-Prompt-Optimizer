"""
database.py - Database Layer for PromptOpt (Member 3)

Manages SQLite persistence via SQLAlchemy models for:
- prompts: Original user prompts and initial heuristic scores
- optimized_prompts: Iteratively refined prompts and Bayesian/gradient search metadata
- responses: LLM generated outputs for original vs optimized prompts
- feedbacks: User ratings, comments, and subjective quality assessments
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Text, DateTime, ForeignKey, Boolean
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_PATH = os.environ.get("PROMPTOPT_DB_PATH", os.path.join(os.path.dirname(__file__), "promptopt.db"))
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- SQLALCHEMY MODELS ---

class PromptRecord(Base):
    __tablename__ = "prompts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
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

    # Relationships
    optimized_prompts = relationship("OptimizedPromptRecord", back_populates="prompt", cascade="all, delete-orphan")
    responses = relationship("ResponseRecord", back_populates="prompt", cascade="all, delete-orphan")
    feedbacks = relationship("FeedbackRecord", back_populates="prompt", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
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
    rating = Column(Integer, nullable=False) # 1 to 5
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

# Initialize tables
def init_db():
    Base.metadata.create_all(bind=engine)

# Helper CRUD functions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def save_prompt_analysis(prompt_text: str, analysis: Dict[str, Any], score_data: Dict[str, Any], weaknesses: List[str]) -> PromptRecord:
    init_db()
    with SessionLocal() as db:
        metrics = analysis.get("metrics", {})
        record = PromptRecord(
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
            weaknesses_json=json.dumps(weaknesses)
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
            history_json=json.dumps(opt_result.get("optimization_history", []))
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

def save_response_evaluation(prompt_id: int, model_name: str, orig_resp: str, opt_resp: str, eval_data: Dict[str, Any]) -> ResponseRecord:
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
            better_response=eval_data.get("better_response", "optimized")
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

def save_user_feedback(prompt_id: Optional[int], rating: int, comments: str) -> FeedbackRecord:
    init_db()
    with SessionLocal() as db:
        record = FeedbackRecord(
            prompt_id=prompt_id,
            rating=rating,
            comments=comments
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

def get_history_records(limit: int = 50) -> List[Dict[str, Any]]:
    init_db()
    with SessionLocal() as db:
        prompts = db.query(PromptRecord).order_by(PromptRecord.created_at.desc()).limit(limit).all()
        history = []
        for p in prompts:
            p_data = p.to_dict()
            p_data["optimizations"] = [o.to_dict() for o in p.optimized_prompts]
            p_data["responses"] = [r.to_dict() for r in p.responses]
            p_data["feedbacks"] = [f.to_dict() for f in p.feedbacks]
            history.append(p_data)
        return history

if __name__ == "__main__":
    init_db()
    print("Database tables initialized successfully at", DATABASE_PATH)
