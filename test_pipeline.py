"""
test_pipeline.py - Automated End-to-End Pipeline Verification for Member 3
Tests all 6 FastAPI endpoints according to 1000206537.jpg:
1. POST /analyze
2. POST /optimize
3. POST /generate
4. POST /evaluate
5. POST /feedback
6. GET /history
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_full_pipeline():
    print("=" * 60)
    print("TESTING FULL MEMBER 3 PIPELINE")
    print("=" * 60)

    # 1. Health
    print("\n1. Testing GET /health...")
    resp = requests.get(f"{BASE_URL}/health")
    assert resp.status_code == 200, f"Health check failed: {resp.text}"
    print("[OK] Health OK:", resp.json())

    # 2. POST /analyze
    print("\n2. Testing POST /analyze...")
    test_prompt = "Explain machine learning in simple terms for a beginner."
    resp = requests.post(f"{BASE_URL}/analyze", json={"prompt": test_prompt})
    assert resp.status_code == 200, f"/analyze failed: {resp.text}"
    analyze_data = resp.json()
    prompt_id = analyze_data["prompt_id"]
    print(f"[OK] Analyzed Prompt #{prompt_id}: Score = {analyze_data['overall_score']}, Grade = {analyze_data['grade']}")
    print(f"  Weaknesses detected: {analyze_data['weaknesses']}")

    # 3. POST /optimize
    print("\n3. Testing POST /optimize...")
    resp = requests.post(f"{BASE_URL}/optimize", json={
        "prompt": test_prompt,
        "prompt_id": prompt_id,
        "quality_threshold": 80.0,
        "max_iterations": 6
    })
    assert resp.status_code == 200, f"/optimize failed: {resp.text}"
    opt_data = resp.json()
    print(f"[OK] Optimized Prompt Score: {opt_data['original_score']} -> {opt_data['optimized_score']}")
    print(f"  Technique: {opt_data['prompting_technique']}")
    print(f"  Iterations: {opt_data['iterations']}")
    print(f"  Optimized text preview: {opt_data['optimized_prompt'][:100]}...")

    # 4. POST /generate
    print("\n4. Testing POST /generate...")
    resp_orig = requests.post(f"{BASE_URL}/generate", json={
        "prompt": opt_data["original_prompt"],
        "model_name": "gpt-4o",
        "is_optimized": False
    })
    assert resp_orig.status_code == 200
    orig_output = resp_orig.json()["response_text"]

    resp_opt = requests.post(f"{BASE_URL}/generate", json={
        "prompt": opt_data["optimized_prompt"],
        "model_name": "gpt-4o",
        "is_optimized": True
    })
    assert resp_opt.status_code == 200
    opt_output = resp_opt.json()["response_text"]
    print(f"[OK] Generated responses for original and optimized prompts via gpt-4o")

    # 5. POST /evaluate
    print("\n5. Testing POST /evaluate...")
    resp = requests.post(f"{BASE_URL}/evaluate", json={
        "prompt_id": prompt_id,
        "model_name": "gpt-4o",
        "original_response": orig_output,
        "optimized_response": opt_output
    })
    assert resp.status_code == 200, f"/evaluate failed: {resp.text}"
    eval_data = resp.json()
    print(f"[OK] Evaluation: Overall = {eval_data['overall_score']}, Improvement = {eval_data['improvement']}%, Verdict = {eval_data['better_response']}")

    # 6. POST /feedback
    print("\n6. Testing POST /feedback...")
    resp = requests.post(f"{BASE_URL}/feedback", json={
        "prompt_id": prompt_id,
        "rating": 5,
        "comments": "Excellent optimization, highly structured output."
    })
    assert resp.status_code == 200, f"/feedback failed: {resp.text}"
    print(f"[OK] Feedback saved successfully: {resp.json()}")

    # 7. GET /history
    print("\n7. Testing GET /history...")
    resp = requests.get(f"{BASE_URL}/history?limit=10")
    assert resp.status_code == 200, f"/history failed: {resp.text}"
    history_data = resp.json()
    print(f"[OK] History retrieved: {history_data['count']} record(s) in SQLite database")

    print("\n" + "=" * 60)
    print("ALL 6 ENDPOINTS PASSED SUCCESSFULLY! PIPELINE VERIFIED 100%")
    print("=" * 60)

if __name__ == "__main__":
    test_full_pipeline()
