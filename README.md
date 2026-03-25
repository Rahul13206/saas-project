# SaaS Project Management Backend 🚀

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue.svg)
![Docker](https://img.shields.io/badge/Docker-Enabled-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

A complete, high-performance SaaS Project Management backend engineered with FastAPI and PostgreSQL.

## Features List
This robust API comprises 6 fully-featured modules:
1. **Authentication and Security**: JWT tokens, bcrypt password hashing, and role-based access control. Implements Celery-backed welcome and verification emailing.
2. **Organization Management**: Create orgs, multi-tenant role isolation (Admin, Manager, Employee), and secure token-based user invitations.
3. **Project Management**: Group initiatives securely within organizations under Active, Completed, or Archived statuses.
4. **Task Management**: Prioritized ticketing systems inside projects, assignee bindings, physical file attachments (max 10MB), and automated deadline scheduling.
5. **Time Tracking**: Singular active chronologically-bound user timers. Auto duration calculations, comprehensive project reports, and weekly team aggregation queries. 
6. **Analytics Dashboard**: Heavily optimized SQLAlchemy aggregation algorithms spanning Project overviews, productivity, and an advanced Employee Performance Score dynamically weighted natively inside PostgreSQL structures.
7. **Advanced Notification System**: Celery-backed asynchronous email triggers for User Welcome, Password Resets, Weekly Productivity Summaries (via Celery Beat), Task Assignments, Organization Invites, and 48h/24h/2h sequential Deadline Reminders.

## Technology Stack

| Technology | Purpose |
| ---------- | ------- |
| **FastAPI** | High-performance asynchronous API framework |
| **PostgreSQL**| Primary Relational Database |
| **SQLAlchemy**| ORM for database queries and schema definitions |
| **Alembic** | Database migration management |
| **Celery** | Distributed task queue for emailing and heavy chron jobs |
| **Redis** | Broker and backend for Celery tasks |
| **Pytest** | Full structural API testing with mocked data |
| **Docker** | Containerization of the local deployment stack |

## Project Structure

```text
saas_project/
├── alembic/                # Database migrations
├── app/
│   ├── api/                # API routes and dependencies
│   ├── core/               # Configuration and security bounds
│   ├── models/             # SQLAlchemy Table definitions
│   ├── schemas/            # Pydantic validation schemas
│   ├── services/           # DB interactions & business logic
│   ├── tasks/              # Celery workers and chron beats
│   └── utils/              # Helper functions (e.g. SMTP)
├── tests/                  # Pytest automated test suites
├── .env.example            # Environment variables template
├── docker-compose.yml      # Service orchestration
├── Dockerfile              # App container configurations
├── main.py                 # FastAPI Application entrypoint
├── requirements.txt        # Python package dependencies
└── README.md               # Documentation
```

## Prerequisites
- **Python**: 3.11 or higher
- **Docker** and **Docker Compose** (for Quick Start)

## Quick Start (with Docker)

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd saas_project
   ```

2. **Configure Environment Variables**:
   ```bash
   cp .env.example .env
   # Update variables in .env if needed (e.g. your SMTP credentials for emails)
   ```

3. **Build and spin up the containers**:
   ```bash
   docker-compose up --build
   ```
   *(This brings up the FastAPI App, PostgreSQL DB, Redis, Celery Worker, and Celery Beat)*

4. **Run initial Database Migrations**:
   Open a new terminal and execute inside the app container:
   ```bash
   docker-compose exec app alembic upgrade head
   ```

## Local Development Setup (without Docker)

1. **Setup Python Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Start a local Postgres and Redis Instance** and configure your `.env` appropriately.
3. **Run Migrations**:
   ```bash
   alembic upgrade head
   ```
4. **Boot FastAPI**:
   ```bash
   uvicorn main:app --reload
   ```
5. **Start Celery worker** (in a new terminal):
   ```bash
   celery -A app.tasks.celery_app.celery_app worker --loglevel=info
   ```
6. **Start Celery Beat** (in a new terminal):
   ```bash
   celery -A app.tasks.celery_app.celery_app beat --loglevel=info
   ```

## Environment Variables

| Variable | Description | Example |
| -------- | ----------- | ------- |
| `PROJECT_NAME` | Name shown on Swagger | `FastAPI SaaS` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@db:5432/saas` |
| `SECRET_KEY` | JWT generation secret | `your-secure-secret-key` |
| `REDIS_URL` | Celery broker URL | `redis://redis:6379/0` |
| `SMTP_HOST` | Email SMTP server | `smtp.gmail.com` |
| `FRONTEND_URL` | UI endpoint for email links| `http://localhost:3000` |

## API Endpoints Summary

Interactive documentation available at `http://localhost:8000/docs` (Swagger) and `http://localhost:8000/redoc`.

### Authentication
- `POST /auth/register`: Register user
- `POST /auth/login`: Issue access & refresh tokens
- `GET /auth/me`: Fetch current user info
- `POST /auth/refresh-token`: Refresh JWT access
- `POST /auth/verify-email`: Verify email based on query token
- `POST /auth/logout`: Invalidate session logic

### Organizations
- `POST /organizations/`: Create new organization
- `GET /organizations/`: List user's organizations
- `GET /organizations/{id}`: View details
- `PUT /organizations/{id}`: Update info (Admin)
- `DELETE /organizations/{id}`: Delete org (Admin)
- `POST /organizations/{id}/invite`: Invite member (Admin)
- `POST /organizations/accept-invite/{token}`: Accept invite
- `GET /organizations/{id}/members`: List members
- `PATCH /organizations/{id}/members/{user_id}/role`: Mutate member role (Admin)
- `DELETE /organizations/{id}/members/{user_id}`: Kick member (Admin)

### Projects & Tasks
- `POST /projects/`: Create a project
- `GET /projects/`: List projects internally 
- `GET /tasks/`: Query tasks parametrically
- `POST /tasks/`: Construct customized task
- `PATCH /tasks/{id}/status`: Fast status bumps (Todo/In Progress/Done)
- `POST /tasks/{id}/upload`: Attach physical payload via multipart form

### Time Tracking
- `POST /time/start`: Launch timer
- `POST /time/stop`: Terminate isolated active timer constraint
- `GET /time/active`: Pull running timer configs
- `GET /time/logs`: Fetch paginated tracking bounds
- `GET /time/report/weekly`: Analyze employee weekly velocity 

### Analytics Dashboard
- `GET /analytics/overview`: Org-level counts and completion rates
- `GET /analytics/projects/{project_id}`: Dedicated per-project metrics
- `GET /analytics/employees`: Calculated Employee Performance Scores (0-100 scalar target)
- `GET /analytics/productivity`: 7-day trailing velocity stats

## Running Tests
Tests are orchestrated via Pytest mapping sequentially over an in-memory SQLite schema utilizing httpx FastAPI test clients. 

```bash
# Inside the docker container, or locally with virtual environment
pytest tests/ -v
```

## Contributing
Please format any pull requests via generic PEP-8 syntax structures aligning tightly with the defined Alembic declarative bounds structure. Feel free to open issues tracing bugs or performance enhancements.

## License
Provided under the [MIT License](LICENSE).

---
**Mentorship & Internship Documentation**
This architecture was designed and strictly implemented as part of a formal SaaS Python-backend Internship pipeline, aiming for stringent adherence to structural bounds, robust dependency injections, normalized PostgreSQL querying efficiency, and background queue asynchronous scheduling via Redis/Celery.
