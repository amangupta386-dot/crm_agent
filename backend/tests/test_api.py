import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Use in-memory SQLite for tests before app imports settings-heavy modules
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["LLM_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""

from app.database import Base, get_db
from app.main import app
from app.auth import seed_demo_users
from app.services.ai_service import ai_service


@pytest.fixture()
def client():
    # Keep unit tests on offline fallbacks even if a local .env has Groq keys
    ai_service.api_key = ""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_demo_users(db)
    db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def auth_headers(client):
    resp = client.post("/auth/login", json={"username": "demo", "password": "demo"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_login_success(client):
    resp = client.post("/auth/login", json={"username": "sales", "password": "sales123"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["username"] == "sales"


def test_login_failure(client):
    resp = client.post("/auth/login", json={"username": "sales", "password": "wrong"})
    assert resp.status_code == 401


def test_customers_require_auth(client):
    resp = client.get("/customers")
    assert resp.status_code == 401


def test_customer_crud(client, auth_headers):
    create = client.post(
        "/customers",
        headers=auth_headers,
        json={
            "name": "Acme Corp",
                "email": "contact@acme.example",
            "company": "Acme",
            "status": "lead",
            "deal_value": 10000,
            "phone": "555-0100",
            "tags": "enterprise,saas",
        },
    )
    assert create.status_code == 201
    customer = create.json()
    cid = customer["id"]
    assert customer["name"] == "Acme Corp"

    listed = client.get("/customers", headers=auth_headers)
    assert listed.status_code == 200
    assert any(c["id"] == cid for c in listed.json())

    got = client.get(f"/customer/{cid}", headers=auth_headers)
    assert got.status_code == 200
    assert got.json()["email"] == "contact@acme.example"

    updated = client.put(
        f"/customer/{cid}",
        headers=auth_headers,
        json={"status": "prospect", "deal_value": 25000},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "prospect"
    assert updated.json()["deal_value"] == 25000

    deleted = client.delete(f"/customer/{cid}", headers=auth_headers)
    assert deleted.status_code == 204
    missing = client.get(f"/customer/{cid}", headers=auth_headers)
    assert missing.status_code == 404


def test_duplicate_email(client, auth_headers):
    payload = {
        "name": "One",
        "email": "dup@test.com",
        "company": "X",
    }
    assert client.post("/customers", headers=auth_headers, json=payload).status_code == 201
    assert client.post("/customers", headers=auth_headers, json=payload).status_code == 400


def test_notes_and_timeline(client, auth_headers):
    cust = client.post(
        "/customers",
        headers=auth_headers,
        json={"name": "Note Co", "email": "notes@example.com", "company": "NoteCo"},
    ).json()
    cid = cust["id"]

    note = client.post(
        "/notes",
        headers=auth_headers,
        json={
            "customer_id": cid,
            "title": "Discovery call",
            "content": "Discussed pricing and timeline. Interested in Q3 rollout.",
            "note_type": "call",
        },
    )
    assert note.status_code == 201
    assert note.json()["customer_id"] == cid

    notes = client.get(f"/notes/{cid}", headers=auth_headers)
    assert notes.status_code == 200
    assert len(notes.json()) == 1

    timeline = client.get(f"/timeline/{cid}", headers=auth_headers)
    assert timeline.status_code == 200
    events = timeline.json()
    types = {e["event_type"] for e in events}
    assert "created" in types
    assert "note_added" in types


def test_ai_follow_up_fallback(client, auth_headers):
    cust = client.post(
        "/customers",
        headers=auth_headers,
        json={"name": "AI Co", "email": "ai@example.com", "company": "AICo", "status": "prospect"},
    ).json()
    client.post(
        "/notes",
        headers=auth_headers,
        json={
            "customer_id": cust["id"],
            "title": "Intro",
            "content": "First meeting went well. Need proposal.",
            "note_type": "meeting",
        },
    )
    resp = client.post(
        "/ai/follow-up-email",
        headers=auth_headers,
        json={"customer_id": cust["id"], "extra_context": "Mention Q3"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == "follow_up_email"
    assert data["used_fallback"] is True
    assert "Subject:" in data["result"] or "follow" in data["result"].lower()


def test_ai_summarize_requires_notes(client, auth_headers):
    cust = client.post(
        "/customers",
        headers=auth_headers,
        json={"name": "Empty", "email": "empty@example.com"},
    ).json()
    resp = client.post(
        "/ai/summarize-notes",
        headers=auth_headers,
        json={"customer_id": cust["id"]},
    )
    assert resp.status_code == 400


def test_ai_next_best_action_and_meeting(client, auth_headers):
    cust = client.post(
        "/customers",
        headers=auth_headers,
        json={"name": "NBA Co", "email": "nba@example.com", "status": "lead"},
    ).json()
    cid = cust["id"]
    client.post(
        "/notes",
        headers=auth_headers,
        json={"customer_id": cid, "content": "Expressed interest in demo.", "note_type": "general"},
    )

    nba = client.post(
        "/ai/next-best-action",
        headers=auth_headers,
        json={"customer_id": cid},
    )
    assert nba.status_code == 200
    assert nba.json()["used_fallback"] is True

    meeting = client.post(
        "/ai/meeting-summary",
        headers=auth_headers,
        json={
            "customer_id": cid,
            "meeting_title": "Kickoff",
            "meeting_notes": "Talked budget, timeline, and stakeholders. Next: send proposal.",
        },
    )
    assert meeting.status_code == 200
    assert "Summary" in meeting.json()["result"] or "summary" in meeting.json()["result"].lower()


def test_customer_search(client, auth_headers):
    client.post(
        "/customers",
        headers=auth_headers,
        json={"name": "Zephyr Labs", "email": "z@zephyr.example", "company": "Zephyr"},
    )
    client.post(
        "/customers",
        headers=auth_headers,
        json={"name": "Other Inc", "email": "o@other.example", "company": "Other"},
    )
    resp = client.get("/customers?q=Zephyr", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["name"] == "Zephyr Labs"
