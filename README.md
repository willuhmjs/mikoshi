# Mikoshi

Mikoshi is a Retrieval-Augmented Generation (RAG) and LLM application built with a FastAPI backend and a SvelteKit frontend. It utilizes PostgreSQL with `pgvector` for vector storage and Redis for queuing/caching.

## Project Structure

- **`mikoshi-backend/`**: Python FastAPI application handling ingestion, RAG logic, and LLM interactions.
- **`mikoshi-ui/`**: SvelteKit application using Skeleton UI and Tailwind CSS.
- **`data/`**: Local data storage for Postgres (ignored in git).

## Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy, LangChain, HuggingFace Transformers, Torch.
- **Frontend**: SvelteKit, TypeScript, Tailwind CSS, Skeleton UI.
- **Database**: PostgreSQL 16 (pgvector image).
- **Cache/Queue**: Redis.

## Getting Started

### Prerequisites

- Docker and Docker Compose

### Running with Docker Compose

The easiest way to run the full stack is using Docker Compose.

```bash
docker-compose up --build
```

This will start:
- Frontend: [http://localhost:3000](http://localhost:3000)
- Backend: [http://localhost:8000](http://localhost:8000) (Docs at /docs)
- Database: localhost:5433 (mapped from container 5432)
- Redis: localhost:6379

## Local Development

If you prefer to run services locally without Docker (except maybe the DB):

### Backend

1. Navigate to `mikoshi-backend`.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the server:
   ```bash
   uvicorn main:app --reload
   ```

### Frontend

1. Navigate to `mikoshi-ui`.
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```

## Environment Variables

The project is currently configured to use environment variables defined in `docker-compose.yml`. For local development, you may need to create `.env` files in the respective directories mirroring those values.

**Backend Defaults:**
- `DATABASE_URL`: `postgresql://postgres:postgres@localhost:5433/mikoshi` (Note: host/port differs if running outside docker)
- `REDIS_URL`: `redis://localhost:6379/0`
