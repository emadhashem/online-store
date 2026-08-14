# Online Store API

A FastAPI-based e-commerce backend with JWT auth (access + refresh tokens),
password reset flow, rate limiting, and Alembic-managed PostgreSQL migrations.

## Prerequisites

- Python 3.13
- [uv](https://docs.astral.sh/uv/) (used for virtualenv + package management)
- PostgreSQL 16 (only if running without Docker)
- Docker + Docker Compose (only if running with Docker)

## Project layout

```
── online-store/
    ├── main.py              # FastAPI app entrypoint
    ├── requirements.txt
    ├── alembic/             # migration scripts
    ├── alembic.ini
    ├── common/              # settings, JWT/rate-limit/cookie helpers
    ├── database/            # SQLAlchemy models, engine config, seed script
    ├── email_utils/          # email sender abstraction (console sender in dev)
    ├── routers/auth/         # auth endpoints, schemas, dependencies
    ├── Dockerfile
    ├── docker-compose.yml
    └── .env.example
```

## Option A — Run locally (no Docker)

1. **From `online-store/`, create the virtualenv one directory up** (it's shared at the project root, alongside `online-store/`, not inside it):
   ```bash
   cd online-store
   uv venv --python 3.13 ../.venv
   source ../.venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   uv pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and fill in real values — see [Environment variables](#environment-variables) below.

4. **Start PostgreSQL** (must be running locally and match the credentials in `.env`; e.g. via `brew services start postgresql@16`, or your own local install). Create the `shop` database if it doesn't exist:
   ```bash
   createdb shop
   ```

5. **Run migrations:**
   ```bash
   alembic upgrade head
   ```

6. **(Optional) Seed sample data:**
   ```bash
   python -m database.seed
   ```

7. **Run the app:**
   ```bash
   uvicorn main:app --reload
   ```
   Visit `http://localhost:8000/docs` for interactive API docs, or `http://localhost:8000/health` for a liveness check.

   Steps 1–7 are all run from `online-store/` — only the venv itself (step 1) lives one level up, since it's shared project-wide rather than tied to this one app.


1. **Create the virtualenv** (from the `enginering roadmap` root, one level above `online-store`):
   ```bash
   uv venv --python 3.13 .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   uv pip install -r online-store/requirements.txt
   ```

3. **Set up environment variables:**
   ```bash
   cd online-store
   cp .env.example .env
   ```
   Then edit `.env` and fill in real values — see [Environment variables](#environment-variables) below.

4. **Start PostgreSQL** (must be running locally and match the credentials in `.env`; e.g. via `brew services start postgresql@16`, or your own local install). Create the `shop` database if it doesn't exist:
   ```bash
   createdb shop
   ```

5. **Run migrations:**
   ```bash
   alembic upgrade head
   ```

6. **(Optional) Seed sample data:**
   ```bash
   python -m database.seed
   ```

7. **Run the app:**
   ```bash
   uvicorn main:app --reload
   ```
   Visit `http://localhost:8000/docs` for interactive API docs, or `http://localhost:8000/health` for a liveness check.

   All commands from steps 3–7 must be run from inside `online-store/`, with the venv from step 1 activated.

## Option B — Run with Docker

1. **Set up environment variables:**
   ```bash
   cd online-store
   cp .env.example .env
   ```
   Edit `.env` and set `POSTGRES_PASSWORD` (and any other secrets) to real values. Note: the `ASYNC_DATABASE_URL`/`DATABASE_URL` host in `.env` (`localhost`) is only used for Option A above — `docker-compose.yml` overrides the database host to `db` (the compose service name) automatically, so you don't need to edit those two lines for Docker.

2. **Build the images:**
   ```bash
   docker compose build
   ```

3. **Start the database and wait for it to be healthy:**
   ```bash
   docker compose up -d db
   ```

4. **Run migrations** (one-shot job, exits after completing):
   ```bash
   docker compose run --rm migrate
   ```

5. **Start the app:**
   ```bash
   docker compose up -d app
   ```

6. **Check it's running:**
   ```bash
   docker compose logs -f app
   curl http://localhost:8000/health
   ```
   API docs at `http://localhost:8000/docs`.

7. **Stop everything:**
   ```bash
   docker compose down          # stop containers, keep the DB volume
   docker compose down -v       # stop containers AND wipe the DB volume
   ```

## Environment variables

| Variable | Used by | Example |
|---|---|---|
| `ASYNC_DATABASE_URL` | App + Alembic (async engine) | `postgresql+asyncpg://postgres:password@localhost:5432/shop` |
| `DATABASE_URL` | Reserved for sync tooling (not currently used by the app or Alembic) | `postgresql+psycopg2://postgres:password@localhost:5432/shop` |
| `POSTGRES_PASSWORD` | Docker Compose only — sets the `db` container's password and is substituted into the two URLs above for in-container traffic | `password` |
| `JWT_SECRET_KEY` | Signs access tokens | any long random string |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `30` |

Never commit a real `.env` — only `.env.example` (with placeholder values) is meant to be tracked in git.

## Running migrations after a model change

```bash
alembic revision --autogenerate -m "describe the change"
```
Always read the generated file in `alembic/versions/` before running `alembic upgrade head` — autogenerate is a diff tool, not a guarantee of correctness.
