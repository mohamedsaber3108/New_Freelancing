# Connecting the frontend to the real backend

By default the React frontend runs on its **mock adapter** — no backend needed. The real Django
API is opt-in via env, and the public surface of the service layer is identical either way, so
no UI/hook/service code changes when you switch.

## 1. Run the backend with demo data
```bash
cd backend
# dev DB (SQLite) — or use Docker for Postgres (see docs/DOCKER.md)
$env:DJANGO_SETTINGS_MODULE="config.settings.development"   # PowerShell
python manage.py migrate
python manage.py seed_dev        # admin@usam.local / admin12345
python manage.py seed_taxonomy   # skills ontology
python manage.py seed_catalog    # categories
python manage.py seed_demo       # rich cross-domain demo data (M3–M9)
python manage.py runserver 127.0.0.1:8000
```
`seed_demo` creates two demo accounts (password `demo12345`):
- `demo.freelancer@usam.local` — provider with services, a team, an expert, reputation,
  a retainer, notifications, CRM leads/clients.
- `demo.client@usam.local` — client with a request, a funded project + milestones, a contract.

## 2. Point the frontend at it
Create `.env.local` in the repo root:
```
VITE_API_URL=http://127.0.0.1:8000
```
(Or `VITE_USE_REAL_API=true` for same-origin/proxy setups.) Then:
```bash
bun install
bun run dev
```
The client selects the real transport when `VITE_USE_REAL_API=true` OR `VITE_API_URL` is set
(see `src/services/api-client.ts`). It calls `${VITE_API_URL}/api/v1/...`, attaches the JWT
access token, and transparently refreshes on 401.

## 3. Verified end-to-end (real API, seeded data)
| Surface | Endpoint | Result |
|---------|----------|--------|
| Talent list | `GET /providers` | 3 providers |
| Services / Solutions / Teams | `GET /services` `/solutions` `/teams` | non-empty |
| Client projects | `GET /org/projects` | 1 funded project + milestones |
| Client contracts | `GET /platform/contracts` | 1 active contract |
| Freelancer reputation | `GET /freelancer/reputation` | score 97, 1 review |
| Freelancer retainers | `GET /freelancer/retainers` | 1 retainer |
| Notifications | `GET /platform/notifications` | 1 notification |

CORS: set `CORS_ALLOWED_ORIGINS` on the backend to the frontend origin (e.g.
`http://localhost:5173` or `http://localhost:8080`).
