# How to Run — Onboarding Assistant

Complete guide for running all three services locally and with Docker.

---

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Frontend      │────▶│   Backend        │────▶│   AI Service    │
│   React + Vite  │     │   Spring Boot    │     │   FastAPI + RAG │
│   Port: 5173    │     │   Port: 8081     │     │   Port: 8000    │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                                │
                                ▼
                        ┌──────────────┐
                        │   MongoDB    │
                        │   Atlas      │
                        └──────────────┘
```

---

## Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| Python | 3.14+ | `py --version` |
| Java | 21+ | `java --version` |
| Maven | 3.9+ | `mvn --version` |
| Node.js | 20+ | `node --version` |
| npm | 9+ | `npm --version` |
| Docker | 24+ | `docker --version` (optional) |

---

## Option 1: Run Each Service Locally (Development)

### Step 1: AI Service (Python)

```bash
cd ai_service

# Create virtual environment
py -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure
copy .env.example .env
# Edit .env → add your GOOGLE_API_KEY

# Run
py main.py
```

> **Runs on:** http://localhost:8000
> **Health check:** http://localhost:8000/health
> **API docs:** http://localhost:8000/docs (Swagger UI)

---

### Step 2: Backend (Spring Boot)

```bash
cd backend

# Build
mvn clean package -DskipTests

# Run
mvn spring-boot:run
```

> **Runs on:** http://localhost:8081
> **Expects AI service at:** http://localhost:8000 (configured in `application.properties`)

**Configuration files:**
- `src/main/resources/application.properties` — local dev settings
- `src/main/resources/application-prod.properties` — production overrides via env vars

**Required env vars for production:**
| Variable | Description |
|----------|-------------|
| `AI_SERVICE_URL` | AI service URL (default: `http://localhost:8000`) |
| `SPRING_DATA_MONGODB_URI` | MongoDB connection string |
| `SPRING_MAIL_USERNAME` | SMTP email username |
| `SPRING_MAIL_PASSWORD` | SMTP email app password |

---

### Step 3: Frontend (React + Vite)

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

> **Runs on:** http://localhost:5173
> **API calls proxied to:** Backend at http://localhost:8081

**Note:** In development, configure Vite proxy to forward `/api` to the backend. In production (Docker), nginx handles this.

---

## Option 2: Run with Docker Compose (Production)

### Step 1: Setup Environment

```bash
# From project root
copy .env.example .env
```

Edit `.env` with your values:
```env
GOOGLE_API_KEY=your_google_api_key_here
SPRING_DATA_MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/onboarding_db
SPRING_MAIL_USERNAME=your-email@gmail.com
SPRING_MAIL_PASSWORD=your-app-password
```

### Step 2: Build & Run

```bash
docker-compose up --build
```

### Step 3: Access

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost |
| **Backend API** | http://localhost:8081 |
| **AI Service** | http://localhost:8000 |
| **AI Swagger Docs** | http://localhost:8000/docs |

### Docker Services Overview

| Service | Container Name | Dockerfile | Port |
|---------|---------------|-----------|------|
| AI Service | `ai-service` | `ai_service/Dockerfile` | 8000 |
| Backend | `backend-service` | `backend/Dockerfile` | 8081 |
| Frontend | `frontend` | `frontend/Dockerfile` | 80 |

### Stopping

```bash
docker-compose down
```

---

## Service Endpoints Quick Reference

### AI Service (FastAPI)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/chat` | Ask a question (RAG pipeline) |
| `POST` | `/ingest_knowledge` | Upload a document |
| `GET` | `/health` | Health check |
| `GET` | `/stats` | Token usage & cache stats |
| `POST` | `/reload-config` | Hot-reload RAG config |
| `GET` | `/docs` | Swagger UI (auto-generated) |

### Backend (Spring Boot)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Register a new user |
| `POST` | `/api/auth/login` | Login |
| `POST` | `/api/chat/send` | Send a chat message |
| `GET` | `/api/chat/sessions` | List chat sessions |
| `POST` | `/api/admin/upload` | Upload knowledge document |
| `GET` | `/api/admin/unfound` | Get unfound queries |
| `GET` | `/api/admin/feedback` | Get feedback list |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `GOOGLE_API_KEY` error | Ensure `.env` has a valid API key from [Google AI Studio](https://aistudio.google.com/apikey) |
| AI service can't start | Check Python version: `py --version` (needs 3.14+) |
| Backend can't reach AI | Verify AI service is running on port 8000 first |
| MongoDB connection fail | Check `SPRING_DATA_MONGODB_URI` in properties or env |
| Frontend API 404 | In dev: check Vite proxy config. In Docker: nginx proxies `/api` → backend |
| `faiss-cpu` install fails | Ensure C++ build tools are installed: `pip install faiss-cpu` |

---

## Tech Stack Summary

| Layer | Technology | Version |
|-------|-----------|---------|
| AI / LLM | Google Gemini 2.5 Flash | via google-genai 1.63.0 |
| AI / Embeddings | gemini-embedding-001 | 768-dim vectors |
| AI / Vector DB | FAISS (Meta) | faiss-cpu 1.13.2 |
| AI / Framework | FastAPI + Uvicorn | 0.129.0 / 0.40.0 |
| Backend | Spring Boot + Java 21 | Maven 3.9 |
| Frontend | React 18 + Vite 5 | Node 20 |
| Database | MongoDB Atlas | Cloud-hosted |
| Containerization | Docker Compose | Multi-service |
