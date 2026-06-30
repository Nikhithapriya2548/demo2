# Cable Automation Workflow Simulator

A production-ready platform for designing, simulating, and monitoring cable manufacturing automation workflows. Built with a React + FastAPI stack, real-time WebSocket updates, and SimPy-based discrete-event simulation.

> **Status:** Project scaffold — folder structure, dependencies, Docker, and documentation are in place. Business logic is not yet implemented.

## Tech Stack

| Layer        | Technology                          |
| ------------ | ----------------------------------- |
| Frontend     | React 18, Vite, Material UI, React Flow (`@xyflow/react`) |
| Backend      | FastAPI, Python 3.12                |
| Database     | PostgreSQL 16, SQLAlchemy (async), Alembic |
| Real-time    | WebSockets (FastAPI + native browser API) |
| Simulation   | SimPy                               |
| Auth         | JWT (python-jose, passlib)          |
| Containers   | Docker, Docker Compose              |

## Project Structure

```
.
├── docker-compose.yml          # Multi-service orchestration
├── .env.example                # Root environment template
├── README.md
├── docs/
│   └── ARCHITECTURE.md         # System design documentation
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py             # FastAPI entry point
│   │   ├── config.py           # Pydantic settings
│   │   ├── database.py         # SQLAlchemy async engine
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   ├── router.py
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       └── endpoints/
│   │   │           ├── auth.py
│   │   │           ├── workflows.py
│   │   │           └── simulations.py
│   │   ├── core/
│   │   │   └── security.py     # JWT utilities (stub)
│   │   ├── models/
│   │   │   └── base.py         # ORM mixins
│   │   ├── schemas/
│   │   │   └── common.py
│   │   ├── services/
│   │   │   └── simulation/     # SimPy engine (stub)
│   │   └── websockets/
│   │       ├── manager.py
│   │       └── router.py
│   └── tests/
└── frontend/
    ├── Dockerfile              # Dev + production multi-stage
    ├── nginx.conf
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── api/                # Axios client
        ├── auth/               # Auth context (stub)
        ├── components/
        ├── flows/              # React Flow canvas (stub)
        ├── hooks/              # useWebSocket
        ├── pages/
        ├── theme/
        └── types/
```

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (recommended), **or**
- Python 3.12+, Node.js 22+, PostgreSQL 16

## Quick Start (Docker)

```bash
# 1. Clone and enter the project
cd cable-automation-simulator

# 2. Create environment file
cp .env.example .env
# Edit .env — change SECRET_KEY and POSTGRES_PASSWORD

# 3. Start all services
docker compose up --build

# 4. Verify
# Backend health:  http://localhost:8000/health
# API docs:        http://localhost:8000/docs
# Frontend:        http://localhost:5173
```

## Local Development (Without Docker)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # or use root .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

### Database Migrations

```bash
cd backend
alembic upgrade head
python -m app.db.seed
```

Default seed credentials: `admin` / `CableSim123!` (same password for all seeded users).

See [`backend/data/sample_datasets.json`](backend/data/sample_datasets.json) for reference datasets.

## Environment Variables

See [`.env.example`](.env.example) for the full list. Key variables:

| Variable | Description | Default |
| -------- | ----------- | ------- |
| `POSTGRES_USER` | Database user | `cable_sim` |
| `POSTGRES_PASSWORD` | Database password | *(change in prod)* |
| `POSTGRES_DB` | Database name | `cable_automation` |
| `DATABASE_URL` | SQLAlchemy async URL | *(derived in Docker)* |
| `SECRET_KEY` | JWT signing key | *(change in prod)* |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL | `30` |
| `CORS_ORIGINS` | Allowed frontend origins | `http://localhost:5173` |
| `VITE_API_BASE_URL` | Frontend → API base URL | `http://localhost:8000` |
| `VITE_WS_BASE_URL` | Frontend → WebSocket base URL | `ws://localhost:8000` |
| `SIMULATION_DEFAULT_TICK_MS` | SimPy tick interval | `100` |
| `SIMULATION_MAX_CONCURRENT` | Max parallel simulations | `10` |

## API Overview (Planned)

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| `POST` | `/api/v1/auth/register` | Register user |
| `POST` | `/api/v1/auth/login` | Obtain JWT |
| `POST` | `/api/v1/auth/refresh` | Refresh token |
| `GET`  | `/api/v1/workflows` | List workflows |
| `POST` | `/api/v1/workflows` | Create workflow |
| `GET`  | `/api/v1/workflows/{id}` | Get workflow |
| `POST` | `/api/v1/simulations/start` | Start simulation |
| `POST` | `/api/v1/simulations/{id}/stop` | Stop simulation |
| `WS`   | `/ws/simulations/{session_id}` | Real-time events |

## Testing

```bash
# Backend
cd backend && pytest

# Frontend lint
cd frontend && npm run lint
```

## Production Notes

1. Generate a strong `SECRET_KEY`: `openssl rand -hex 32`
2. Use the frontend `production` Docker stage with nginx
3. Set `BACKEND_RELOAD=false` and disable debug mode
4. Configure TLS termination at a reverse proxy (nginx, Traefik, etc.)
5. Run Alembic migrations before starting the backend

## Documentation

- [Architecture Guide](docs/ARCHITECTURE.md) — system design, data flow, and component responsibilities
- [Database Schema](docs/DATABASE.md) — ERD, enums, migrations, and seed data

## License

MIT
