# RouteBite AI – Phase 1 MVP

RouteBite AI helps travelers discover restaurants along their planned driving route, compare ratings and actual road detour time/distance, view details, save favorites, and launch navigation.

Built strictly following Spec-Driven Development:
- Source of truth: [`specs/PHASE_1_MVP_SPEC.md`](specs/PHASE_1_MVP_SPEC.md)
- Implementation plan: [`specs/IMPLEMENTATION_PLAN.md`](specs/IMPLEMENTATION_PLAN.md)
- API notes: [`docs/API_NOTES.md`](docs/API_NOTES.md)

## Architecture (Modular Monolith)

- **`backend/`** — Python + FastAPI + Pydantic + SQLAlchemy + Alembic + PostgreSQL/PostGIS
- **`mobile/`** — React Native + Expo + TypeScript + React Navigation + `react-native-maps`
- **`docker-compose.yml`** — Local PostgreSQL 16 + PostGIS 3.4 container

External API keys are kept strictly on the backend. Location autocomplete, place details, route calculation, and photo media are proxied through the FastAPI backend.

---

## Prerequisites

- **Python** 3.11+ (verified with 3.13.7)
- **Node.js** 18+ & npm (verified with Node v24.21.0 / npm 10.8.1)
- **PostgreSQL + PostGIS** (recommended via Docker Compose; note `docker` and `psql` are not pre-installed on this machine's `PATH`)

---

## Local Setup

### 1. Start PostgreSQL + PostGIS (Optional for Mock Mode Tests)

```bash
docker compose up -d db
```

Apply database migrations from `backend/`:

```bash
cd backend
alembic upgrade head
```

> **Note:** When PostgreSQL is unreachable in local `mock` development/tests, route searches, detour caches, and favorites gracefully fall back to in-memory storage so endpoints and tests can still be exercised. Always run with PostgreSQL + PostGIS for persistent storage.

### 2. Backend Setup (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

By default, `.env.example` sets:

```env
MAPS_PROVIDER=mock
```

This lets you develop and test end-to-end without Google API credentials (using deterministic sample data along the Bengaluru → Mysuru corridor).

To enable live Google Maps integrations:

```env
MAPS_PROVIDER=google
GOOGLE_MAPS_API_KEY=your_server_side_key_here
```

API docs are available at `http://localhost:8000/docs`.

### 3. Mobile Setup (Expo + React Native)

```bash
cd mobile
cp .env.example .env
npm install
npm start
```

Update `mobile/.env` if running on a physical device or emulator:

- iOS Simulator: `http://localhost:8000/api/v1`
- Android Emulator: `http://10.0.2.2:8000/api/v1`
- Physical Device: `http://<your-lan-ip>:8000/api/v1`

> **Never** place Google API secrets in `mobile/.env` or `app.json`.

---

## Running Automated Tests

### Backend (`pytest`)

```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```

### Mobile (`tsc` + `jest`)

```bash
cd mobile
npm run typecheck
npm test -- --watchAll=false
```

No paid Google API calls are required for automated tests.

---

## Implemented Phase 1 Endpoints

| Method | Endpoint | Requirement |
|---|---|---|
| `GET` | `/api/v1/health` | Milestone 1 health + DB/provider status |
| `GET` | `/api/v1/locations/autocomplete` | FR-001 origin/destination search proxy |
| `GET` | `/api/v1/locations/details/{place_id}` | FR-001 coordinate resolution proxy |
| `POST` | `/api/v1/routes` | FR-002 route calculation |
| `GET` | `/api/v1/routes/{route_id}` | FR-002 fetch stored route |
| `GET` | `/api/v1/restaurants/along-route` | FR-003, FR-004, FR-005, FR-006 discovery, filter, sort, detour |
| `GET` | `/api/v1/restaurants/{place_id}` | FR-007 restaurant details |
| `GET` | `/api/v1/restaurants/photos/{photo_ref}` | FR-007, NFR-002 backend photo proxy |
| `POST` | `/api/v1/favorites` | FR-009 save favorite (`X-Session-Id` header) |
| `GET` | `/api/v1/favorites` | FR-009 list favorites (`X-Session-Id` header) |
| `DELETE` | `/api/v1/favorites/{place_id}` | FR-009 remove favorite (`X-Session-Id` header) |
