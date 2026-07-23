"""
LLM integration for CRM AI features.

Uses any OpenAI-compatible Chat Completions API (OpenAI, Groq, Azure OpenAI,
Ollama with OpenAI shim, etc.). When no API key is configured, deterministic
template fallbacks are returned so the app remains demoable offline.
"""

from __future__ import annotations

import httpx

from app.config import settings
from app.models import Customer, Note

# ---------------------------------------------------------------------------
# Prompt templates (also documented in README)
# ---------------------------------------------------------------------------

FOLLOW_UP_EMAIL_PROMPT = """You are a professional B2B sales assistant helping a sales executive.

Write a concise, friendly follow-up email for the customer below.
Tone: professional but warm. Length: 120–180 words.
Include: greeting, brief value reminder, one clear CTA, sign-off as the sales owner.

Customer:
- Name: {name}
- Company: {company}
- Status: {status}
- Deal value: {deal_value}
- Owner: {owner}

Recent notes:
{notes}

Extra context from sales exec:
{extra_context}

Return ONLY the email body (Subject line first as "Subject: ...")."""

SUMMARIZE_NOTES_PROMPT = """You are a CRM analyst. Summarize the customer notes into a crisp briefing for a busy sales executive.

Customer: {name} ({company}) — status: {status}

Notes:
{notes}

Produce:
1) Executive summary (2–3 sentences)
2) Key themes (bullet list)
3) Open questions / risks
4) Suggested talking points for next touch

Keep it under 250 words."""

NEXT_BEST_ACTION_PROMPT = """You are a sales strategist. Recommend the single next best action for this account.

Customer:
- Name: {name}
- Company: {company}
- Status: {status}
- Deal value: {deal_value}
- Tags: {tags}

Recent notes:
{notes}

Extra context:
{extra_context}

Respond with:
ACTION: <one concrete action>
WHY: <1–2 sentences>
WHEN: <suggested timing>
TALKING POINTS: <3 short bullets>"""

MEETING_SUMMARY_PROMPT = """You are a sales meeting scribe. Turn raw meeting notes into a structured summary.

Customer: {name} ({company})
Meeting title: {meeting_title}

Raw notes:
{meeting_notes}

Produce markdown with sections:
## Summary
## Decisions
## Action Items (owner + due hint)
## Risks / Blockers
## Follow-up Email Draft (3–4 sentences)"""


class AIService:
    def __init__(self) -> None:
        self.api_key = settings.effective_llm_api_key
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model = settings.effective_llm_model

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def refresh_from_settings(self) -> None:
        """Reload key/model if settings change (e.g. tests)."""
        self.api_key = settings.effective_llm_api_key
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model = settings.effective_llm_model

    def _format_notes(self, notes: list[Note], limit: int = 8) -> str:
        if not notes:
            return "(no notes yet)"
        lines = []
        for n in notes[:limit]:
            title = n.title or n.note_type
            lines.append(f"- [{n.created_at.date()}] ({n.note_type}) {title}: {n.content[:400]}")
        return "\n".join(lines)

    def _customer_context(self, customer: Customer, notes: list[Note], extra: str = "") -> dict:
        return {
            "name": customer.name,
            "company": customer.company or "N/A",
            "status": customer.status,
            "deal_value": customer.deal_value,
            "owner": customer.owner,
            "tags": customer.tags or "none",
            "notes": self._format_notes(notes),
            "extra_context": extra or "(none)",
        }

    async def _chat(self, prompt: str) -> tuple[str, bool]:
        """Returns (text, used_fallback)."""
        if not self.is_configured:
            return self._fallback(prompt), True

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert CRM sales assistant. Be concise and actionable.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.5,
            "max_tokens": 900,
        }
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"].strip()
                return text, False
        except Exception as exc:  # noqa: BLE001 — demo resilience
            return (
                f"[LLM unavailable — using fallback]\n\n{self._fallback(prompt)}\n\n"
                f"(Error: {type(exc).__name__}: {exc})",
                True,
            )

    def _fallback(self, prompt: str) -> str:
        """Deterministic offline responses keyed by prompt intent."""
        lower = prompt.lower()
        # Order matters: more specific intents first (meeting prompt mentions "follow-up email").
        if "sales meeting scribe" in lower or "raw meeting notes" in lower:
            return (
                "## Summary\n"
                "Discussed current needs, constraints, and potential fit. Parties aligned on "
                "continuing the conversation with clearer next steps.\n\n"
                "## Decisions\n- Continue evaluation\n- Share follow-up materials\n\n"
                "## Action Items\n- Sales: send recap and proposed agenda (due: 2 days)\n"
                "- Customer: confirm stakeholders for next meeting\n\n"
                "## Risks / Blockers\n- Timeline and budget not yet confirmed\n\n"
                "## Follow-up Email Draft\n"
                "Thanks for the discussion today. Attached is a short recap and proposed next "
                "steps. Looking forward to aligning on stakeholders and timeline."
            )
        if "next best action" in lower or "sales strategist" in lower:
            return (
                "ACTION: Schedule a discovery call to clarify priorities and decision process\n"
                "WHY: Notes show interest but missing a committed next step and stakeholder map.\n"
                "WHEN: Within 3 business days\n"
                "TALKING POINTS:\n"
                "- Confirm primary pain and desired outcome\n"
                "- Identify economic buyer and influencers\n"
                "- Agree on a mutual action plan with dates"
            )
        if "crm analyst" in lower or "summarize the customer notes" in lower:
            return (
                "1) Executive summary\n"
                "Engagement is active with multiple touchpoints recorded. Core interest areas "
                "and open items are captured below for a quick briefing.\n\n"
                "2) Key themes\n- Ongoing discovery / qualification\n- Need for clearer next step\n"
                "- Relationship building in progress\n\n"
                "3) Open questions / risks\n- Decision timeline unclear\n- Stakeholders not fully mapped\n\n"
                "4) Suggested talking points\n- Confirm goals and success metrics\n"
                "- Align on evaluation criteria\n- Propose a concrete next meeting"
            )
        if "b2b sales assistant" in lower or "write a concise, friendly follow-up email" in lower:
            return (
                "Subject: Quick follow-up on next steps\n\n"
                "Hi there,\n\n"
                "Thank you for the recent conversation. I wanted to follow up and share a short "
                "recap of how we can help your team move forward. Based on our notes, the next "
                "useful step is a focused sync on priorities and timeline.\n\n"
                "Would you be open to a 20-minute call this week?\n\n"
                "Best regards,\nYour sales partner"
            )
        return (
            "AI fallback response: configure LLM_API_KEY for live generation. "
            "Based on available CRM context, recommend a short follow-up call and note capture."
        )

    async def follow_up_email(
        self, customer: Customer, notes: list[Note], extra: str = ""
    ) -> tuple[str, bool]:
        ctx = self._customer_context(customer, notes, extra)
        prompt = FOLLOW_UP_EMAIL_PROMPT.format(**ctx)
        return await self._chat(prompt)

    async def summarize_notes(self, customer: Customer, notes: list[Note]) -> tuple[str, bool]:
        ctx = self._customer_context(customer, notes)
        prompt = SUMMARIZE_NOTES_PROMPT.format(**ctx)
        return await self._chat(prompt)

    async def next_best_action(
        self, customer: Customer, notes: list[Note], extra: str = ""
    ) -> tuple[str, bool]:
        ctx = self._customer_context(customer, notes, extra)
        prompt = NEXT_BEST_ACTION_PROMPT.format(**ctx)
        return await self._chat(prompt)

    async def meeting_summary(
        self,
        customer: Customer,
        meeting_notes: str,
        meeting_title: str = "Sales Meeting",
    ) -> tuple[str, bool]:
        prompt = MEETING_SUMMARY_PROMPT.format(
            name=customer.name,
            company=customer.company or "N/A",
            meeting_title=meeting_title,
            meeting_notes=meeting_notes,
        )
        return await self._chat(prompt)


ai_service = AIService()
