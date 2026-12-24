"""
tests/api/test_pipeline.py - End-to-End API Pipeline Verification
Requires a running FastAPI backend at PROMPTOPT_API_URL (default http://127.0.0.1:8000).
"""

import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("PROMPTOPT_API_URL", "http://127.0.0.1:8000")


def test_full_pipeline():
    # 1. Health + DB connectivity (requires running backend)
    try:
        resp = requests.get(f"{BASE_URL}/health", timeout=5)
    except requests.exceptions.RequestException as exc:
        pytest.skip(f"Integration backend unreachable at {BASE_URL}: {exc}")
    assert resp.status_code == 200
    assert resp.json().get("database") == "connected"

    # 2. Register & Login User A
    email_a = f"user_a_{uuid.uuid4().hex[:8]}@example.com"
    r_reg = requests.post(
        f"{BASE_URL}/auth/register",
        json={"full_name": "User A", "email": email_a, "password": "password123"},
        timeout=5,
    )
    assert r_reg.status_code == 200
    r_login = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": email_a, "password": "password123"},
        timeout=5,
    )
    assert r_login.status_code == 200
    headers_a = {"Authorization": f"Bearer {r_login.json()['token']}"}

    # 3. Guest restrictions on protected endpoints
    assert requests.get(f"{BASE_URL}/history", timeout=5).status_code == 401
    assert requests.post(f"{BASE_URL}/feedback", json={"rating": 5}, timeout=5).status_code == 401

    # 4. POST /analyze
    test_prompt = "Explain machine learning in simple terms for a beginner."
    r_ana = requests.post(f"{BASE_URL}/analyze", json={"prompt": test_prompt}, headers=headers_a, timeout=10)
    assert r_ana.status_code == 200
    prompt_id = r_ana.json()["prompt_id"]

    # 5. POST /optimize (threshold 70.0)
    r_opt = requests.post(
        f"{BASE_URL}/optimize",
        json={"prompt": test_prompt, "prompt_id": prompt_id, "quality_threshold": 70.0, "max_iterations": 6},
        headers=headers_a,
        timeout=15,
    )
    assert r_opt.status_code == 200
    opt_data = r_opt.json()
    assert opt_data["optimization_required"] is True

    # 6. Ownership isolation: User B cannot access User A's prompt_id
    email_b = f"user_b_{uuid.uuid4().hex[:8]}@example.com"
    requests.post(
        f"{BASE_URL}/auth/register",
        json={"full_name": "User B", "email": email_b, "password": "password123"},
        timeout=5,
    )
    tok_b = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": email_b, "password": "password123"},
        timeout=5,
    ).json()["token"]
    r_forbidden = requests.post(
        f"{BASE_URL}/feedback",
        json={"prompt_id": prompt_id, "rating": 5, "comments": "Unauthorized"},
        headers={"Authorization": f"Bearer {tok_b}"},
        timeout=5,
    )
    assert r_forbidden.status_code == 403

    # 7. Missing prompt_id returns 404
    r_missing = requests.post(
        f"{BASE_URL}/feedback",
        json={"prompt_id": 9999999, "rating": 5},
        headers=headers_a,
        timeout=5,
    )
    assert r_missing.status_code == 404

    # 8. Authenticated /feedback & /history
    r_fb = requests.post(
        f"{BASE_URL}/feedback",
        json={"prompt_id": prompt_id, "rating": 5, "comments": "Structured output."},
        headers=headers_a,
        timeout=5,
    )
    assert r_fb.status_code == 200
    r_hist = requests.get(f"{BASE_URL}/history?limit=10", headers=headers_a, timeout=5)
    assert r_hist.status_code == 200
    assert r_hist.json()["count"] >= 1
