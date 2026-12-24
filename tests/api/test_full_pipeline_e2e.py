import os
import tempfile
from fastapi.testclient import TestClient

# Use an isolated temporary SQLite database
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"

import database as db
db.init_db()

from backend.main import app

client = TestClient(app)


def test_full_pipeline_e2e():
    # 1. Health
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"

    # 2. Register & Login
    client.post("/auth/register", json={
        "full_name": "E2E Tester",
        "email": "e2e_test@promptopt.ai",
        "password": "StrongPassword123!",
    })
    login = client.post("/auth/login", json={
        "email": "e2e_test@promptopt.ai",
        "password": "StrongPassword123!",
    })
    assert login.status_code == 200
    token = login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Analyze
    an = client.post("/analyze", json={"prompt": "what is rasengan ?"}, headers=headers)
    assert an.status_code == 200
    pid = an.json()["prompt_id"]
    assert pid is not None

    # 4. Optimize (strictly > 70% target check)
    opt = client.post("/optimize", json={
        "prompt": "what is rasengan ?",
        "prompt_id": pid,
        "provider": "gemini",
        "quality_threshold": 70.0,
    }, headers=headers)
    assert opt.status_code == 200
    opt_data = opt.json()
    assert opt_data["optimized_score"] > 70.0, f"Expected > 70.0, got {opt_data['optimized_score']}"

    # 5. Evaluate
    ev = client.post("/evaluate", json={
        "prompt_id": pid,
        "model_name": "llama-3.1-8b-instant",
        "original_response": "Rasengan is a spinning ball of chakra.",
        "optimized_response": "Rasengan is an A-rank jutsu created by Minato Namikaze that compresses chakra into a spinning sphere.",
    }, headers=headers)
    assert ev.status_code == 200

    # 6. History retrieval
    hist = client.get("/history?limit=10", headers=headers)
    assert hist.status_code == 200

    # 7. Logout
    out = client.post("/auth/logout", headers=headers)
    assert out.status_code == 200
