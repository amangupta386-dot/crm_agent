# PulseCRM — AI-Powered Mini CRM

End-to-end mini CRM for sales executives: customer CRUD, notes, activity timeline, dummy login, and LLM-assisted workflows (follow-up email, note summary, next best action, meeting summary).

One command to start everything:

```bash
docker-compose up --build
```

Then open **http://localhost:3000** (API docs at **http://localhost:8000/docs**).

---

## Setup

### Demo accounts (dummy auth)

| Username | Password   | Role hint      |
|----------|------------|----------------|
| `demo`   | `demo`     | Demo User      |
| `sales`  | `sales123` | Alex Sales     |
| `manager`| `manager123` | Morgan Manager |

### Option A — Docker (recommended)

```bash
# from repo root
cp .env.example .env   # optional: add LLM_API_KEY
docker-compose up --build
```

- Frontend: http://localhost:3000  
- Backend API: http://localhost:8000  
- OpenAPI: http://localhost:8000/docs  

Without `LLM_API_KEY`, AI endpoints still work using **offline fallback templates**.

### Option B — Local development

**Backend**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` → `http://localhost:8000`. Open http://localhost:5173.

### Optional live LLM (Groq — default)

This project is configured for **Groq** by default:

```env
GROQ_API_KEY=gsk_...
# or LLM_API_KEY=gsk_...
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
# also accepted: groq:llama-3.3-70b-versatile
```

Copy `backend/.env.example` → `backend/.env` and set your key. Without a key, AI endpoints still use offline fallback templates.

Other OpenAI-compatible providers still work by changing `LLM_BASE_URL` / `LLM_MODEL`.

### Tests

```bash
cd backend
pip install -r requirements.txt
pytest -q
```

---

## Architecture

```
┌─────────────────┐      /api/*       ┌──────────────────────┐
│  React (Vite)   │ ─────────────────▶│  FastAPI backend     │
│  nginx (Docker) │                   │  JWT dummy auth      │
└─────────────────┘                   │  SQLAlchemy + SQLite │
                                      │  AI service (LLM)    │
                                      └──────────┬───────────┘
                                                 │
                                      ┌──────────▼───────────┐
                                      │  SQLite volume       │
                                      │  customers / notes / │
                                      │  activities / users  │
                                      └──────────────────────┘
                                                 │
                                      ┌──────────▼───────────┐
                                      │ OpenAI-compatible    │
                                      │ API (optional)       │
                                      └──────────────────────┘
```

### Backend layout

| Path | Role |
|------|------|
| `backend/app/main.py` | FastAPI app, CORS, lifespan seed |
| `backend/app/models.py` | User, Customer, Note, Activity |
| `backend/app/routers/*` | REST endpoints |
| `backend/app/services/ai_service.py` | Prompts + LLM / fallback |
| `backend/app/auth.py` | JWT + demo users |
| `backend/tests/` | API + AI unit tests |

### Required API surface

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/customers` | Create customer |
| GET | `/customers` | List / search customers |
| GET | `/customer/{id}` | Get customer |
| PUT | `/customer/{id}` | Update customer |
| DELETE | `/customer/{id}` | Delete customer |
| POST | `/notes` | Create note |
| GET | `/notes/{customer_id}` | List notes |

### Extra endpoints (skill additions)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/auth/login` | Dummy JWT login |
| GET | `/auth/me` | Current user |
| GET | `/timeline/{customer_id}` | Activity timeline |
| POST | `/ai/follow-up-email` | Generate follow-up email |
| POST | `/ai/summarize-notes` | Summarize notes |
| POST | `/ai/next-best-action` | Next best action |
| POST | `/ai/meeting-summary` | Meeting summary |
| GET | `/health` | Health + LLM status |

### Frontend pages

- **Login** — dummy credentials + quick-fill demo accounts  
- **Customer List** — search + status filter  
- **Customer Details — Add / Edit** — full form  
- **Customer Notes** — add / list / delete  
- **Timeline** — auto-logged create/update/note/AI events  
- **AI Assist** — four LLM workflows with copyable output  

---

## Modifications / extras beyond the brief

Documented so reviewers can see intentional additions:

1. **Dummy JWT auth** with seeded demo users (requirement: Login page).  
2. **Activity timeline** model + UI (auto-logged on create/update/notes/AI).  
3. **Customer pipeline fields**: status, deal value, owner, tags, search/filter.  
4. **OpenAI-compatible LLM adapter** + **offline fallbacks** so demos work without keys.  
5. **Meeting summary** accepts raw paste input (not only stored notes).  
6. **AI actions logged** on the timeline for auditability.  
7. **Docker Compose** with nginx reverse-proxy (`/api` → backend), healthchecks, persistent SQLite volume.  
8. **Unit/integration tests** covering CRUD, notes, timeline, AI fallbacks, auth.  
9. **Distinct UI** (teal/forest sales workspace — PulseCRM branding).

---

## AI prompts used

Located in `backend/app/services/ai_service.py`.

### 1. Follow-up email

> You are a professional B2B sales assistant… Write a concise, friendly follow-up email… Include greeting, brief value reminder, one clear CTA… Return ONLY the email body (Subject line first as "Subject: ...").  
> Context injected: name, company, status, deal value, owner, recent notes, extra_context.

### 2. Summarize customer notes

> You are a CRM analyst. Summarize… into a crisp briefing… Produce: Executive summary, Key themes, Open questions/risks, Suggested talking points. Keep under 250 words.

### 3. Next best action

> You are a sales strategist. Recommend the single next best action… Respond with ACTION / WHY / WHEN / TALKING POINTS.

### 4. Meeting summary

> You are a sales meeting scribe. Turn raw meeting notes into structured markdown: Summary, Decisions, Action Items, Risks/Blockers, Follow-up Email Draft.

System message on all LLM calls:

> You are an expert CRM sales assistant. Be concise and actionable.

---

## Tradeoffs

| Choice | Why | Tradeoff |
|--------|-----|----------|
| **SQLite** | Zero-ops for assignment / Docker one-command | Not ideal for multi-writer production scale; swap `DATABASE_URL` to Postgres when needed |
| **JWT in localStorage** | Simple SPA auth for demo | XSS risk vs httpOnly cookies; fine for dummy auth |
| **OpenAI-compatible HTTP** | Works with OpenAI, Groq, Azure, Ollama shim | Not using provider-specific SDKs/features |
| **Template fallbacks** | App remains usable offline / CI | Fallback quality ≠ live LLM |
| **Auth on all CRM routes** | Matches “Login” requirement | Slightly more than a fully open demo API |
| **nginx `/api` proxy** | Single browser origin in Docker | Local Vite uses its own proxy config |

---

## Known limitations

- Auth is **intentionally dummy** — not production identity (no MFA, refresh rotation, RBAC beyond usernames).  
- SQLite file DB — concurrent write contention under heavy load.  
- No email send / calendar integration — AI only **drafts** content.  
- LLM cost/latency depend on the configured provider; failures degrade to fallback text.  
- No pagination on large customer/note lists.  
- Soft-delete / audit history beyond timeline events is not implemented.  
- Frontend has no automated E2E tests (backend unit/API tests are included).

---

## Project structure

```
crm_agent/
├── backend/
│   ├── app/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
├── .env.example
└── README.md
```

## License

MIT — assignment / portfolio use.
