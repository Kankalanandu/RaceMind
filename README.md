# RaceMind – AI-Powered Formula 1 Intelligence Platform

## Project Overview
RaceMind is an Artificial Intelligence-powered Formula 1 race intelligence platform designed to provide predictive analytics, race strategy simulation, circuit intelligence, digital twin simulations, and explainable AI (XAI).

## Phase 1 Architecture
The project follows a modular monolith architecture using:
- **Frontend**: React + TypeScript + Vite
- **Backend**: Python + FastAPI
- **Database**: PostgreSQL (via Docker)
- **Cache**: Redis (via Docker)

## Setup Instructions

### Prerequisites
- Node.js (v18+)
- Python (3.10+)
- Docker & Docker Compose

### 1. Infrastructure (Database & Redis)
```bash
cd infrastructure/docker
docker-compose up -d
```

### 2. Backend (API)
```bash
cd apps/api
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
# source venv/bin/activate

pip install -e ../../packages/config
pip install -e .[dev]

# Start server
uvicorn src.main:app --reload
```

### 3. Frontend (Web)
```bash
cd apps/web
npm install
npm run dev
```

### Testing
- **Backend**: `cd apps/api && pytest`
- **Frontend**: `cd apps/web && npm run build` (tests to be added)

## Documentation Structure
- **Volume 1**: Software Requirements Specification (SRS)
- *(More volumes will be added as architecture matures)*
