from app.services.ai_service import AIService, FOLLOW_UP_EMAIL_PROMPT


def test_format_notes_empty():
    svc = AIService()
    assert svc._format_notes([]) == "(no notes yet)"


def test_fallback_follow_up():
    svc = AIService()
    text = svc._fallback(FOLLOW_UP_EMAIL_PROMPT.format(
        name="Ada",
        company="Lovelace Inc",
        status="prospect",
        deal_value=5000,
        owner="sales",
        notes="- hello",
        extra_context="none",
    ))
    assert "Subject:" in text


def test_is_configured_without_key(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    from app.config import Settings
    # Direct instance with empty key
    svc = AIService()
    svc.api_key = ""
    assert svc.is_configured is False
