# Hospital Management System (HMS)

Full-stack Hospital Management System built with **React + TypeScript + Tailwind CSS**, **Python (FastAPI + SQLAlchemy + Alembic)**, and **MS SQL Server**, containerized with **Docker Compose** and automated with **GitHub Actions CI/CD**.

For the original intake blueprint and clinic checklist, see [HMS_REQUIREMENTS_AND_STEPS.md](./HMS_REQUIREMENTS_AND_STEPS.md).

## Features
- **Public / Kiosk Patient Admission Form (`/admit`)**
  - Tablet-friendly 5-step wizard (Patient Info, Emergency Contact, Medical Info, Preferred Doctor & Ward, Consent)
  - Live doctor status and available bed counts per ward
  - Consent acceptance, signer name, and consent version/timestamp
  - Auto-reset confirmation screen after 45s for clinic tablet privacy
- **Staff Management Portal (`/staff`)**
  - Protected behind a bcrypt-hashed staff password with `HttpOnly` signed JWT cookie & login rate limiting
  - **Dashboard:** Live KPIs (pending queue, admitted patients, available beds, available doctors, recent In/Out feed)
  - **Admissions & In/Out:** Review pending requests, assign doctor & bed atomically (prevents double-booking), log `Temp Out` / `Returned` movements, discharge patients
  - **Doctors & Schedules:** Add/edit doctors, manage weekly shift slots, one-click status toggle (`Available` / `In Consultation` / `On Leave`)
  - **Wards & Beds:** Color-coded visual bed grid with available and occupied statuses
  - **Settings & Audit Log:** Edit clinic name/address/registration no./consent text, change staff password, inspect audit logs

---

## Doctor and Department Management

The authenticated staff portal supports:

- Department listing and creation.
- Doctor registration and profile updates.
- Weekly consultation schedules.
- Doctor availability management.
- Consultation fee configuration.
- Authentication-protected API endpoints.
- Audit logging of management operations.

### Staff Portal

Doctor Management: `/staff/doctors`

### API Endpoints

| Method | Endpoint |
|---|---|
| GET | /api/departments |
| POST | /api/departments |
| GET | /api/doctors |
| POST | /api/doctors |
| PUT | /api/doctors/{doctor_id} |
| PATCH | /api/doctors/{doctor_id}/status |

## Ward and Bed Management

Authenticated staff can open **Wards & Beds** at `/staff/wards` to

- Record each ward’s name, type, and optional daily rate.
- Register beds in a ward by room number and bed label.
- See which beds are available or occupied and how many beds are available in each ward.

The API requires staff authentication and rejects duplicate bed labels within the same room and ward. The audit log records each new ward (`WARD_CREATED`) and bed (`BED_CREATED`).

## Public Patient Admission

The hospital management system provides a public
self-service admission portal for patients and guardians.

### Features

- Multi-step patient registration form
- Emergency contact information
- Medical history collection
- Preferred doctor and ward selection
- Versioned patient consent
- Automatic UHID and admission reference generation
- Pending admission tracking
- Admission audit logging
- Shared kiosk confirmation reset

### Public API Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /api/public/metadata |
| POST | /api/public/admissions |

### Admission Workflow

1. Patient completes the public admission form.
2. Backend validates patient information and consent.
3. Patient and admission records are created.
4. An admission receipt is generated.
5. Admission remains Pending until staff approval.

Doctor and bed allocation are handled by reception staff
in the subsequent admission management workflow.

## Staff Admission Management

Authenticated hospital staff can review and process
patient admission requests submitted through the public
self-service admission portal.

### Features

- Admission listing, filtering and search
- Patient and clinical information review
- Attending doctor assignment
- Available bed allocation
- Admission approval and rejection
- Atomic bed reservation
- Patient admission activity history
- Audit logging

### API Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /api/admissions |
| GET | /api/admissions/{id} |
| POST | /api/admissions/{id}/approve |
| POST | /api/admissions/{id}/reject |

All admission management endpoints require staff
authentication.

Admission approval updates the admission and bed records
within a single database transaction.

## Quick Start (Recommended: Docker Compose with MS SQL Server)

1. Copy `.env.example` to `.env` and update **all** passwords & `JWT_SECRET_KEY`:
   ```bash
   cp .env.example .env
   ```
2. Start the full stack (MS SQL Server 2022 Express + FastAPI + React/Nginx):
   ```bash
   docker compose up -d --build
   ```
3. Open in your browser:
   - Portal Home: `http://localhost:8080`
   - Patient Self-Service Admission Form: `http://localhost:8080/admit`
   - Staff Portal: `http://localhost:8080/staff` (default password from `.env`: `ChangeMe@2026!`)
   - API Docs (dev mode only): `http://localhost:8080/api/docs`

> On first startup, `backend/start.py` waits for MS SQL Server, creates `hms_db` if missing, runs Alembic migrations (`alembic upgrade head`), and idempotently seeds default clinic settings, departments, sample doctors, wards, and beds.

### Production Deployment (HTTPS with Caddy)
```bash
# Set DOMAIN, COOKIE_SECURE=true, strong SA_PASSWORD, JWT_SECRET_KEY, INITIAL_STAFF_PASSWORD in .env
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```
Port `1433` is completely unexposed in production overlay.

---

## Local Development (SQL Server)

Local development uses the same SQL Server backend as Docker. Start the SQL Server
service with Docker Compose, then run the backend locally:

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
$env:DB_HOST="localhost"
$env:DB_PORT="1433"
$env:DB_NAME="hms_db"
$env:DB_USER="sa"
$env:SA_PASSWORD="StrongSqlPass@2026!"
docker compose up -d db
uvicorn app.main:app --reload --port 8000
```

Run tests & lint:
```powershell
pytest
ruff check app tests
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests directly to `http://localhost:8000`.

---

## GitHub Actions CI/CD
- **`.github/workflows/ci.yml`** — Runs on every PR and push to `main`:
  - Backend: `ruff check` + `pytest`
  - Frontend: `npm run lint` + `tsc -b && vite build`
  - Docker: Verifies both `backend/Dockerfile` and `frontend/Dockerfile` build cleanly
- **`.github/workflows/cd.yml`** — Builds & pushes tagged images to GitHub Container Registry (`ghcr.io`) and runs a gated SSH deploy on `v*` tags or manual dispatch (configure a `production` environment with secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, and `DEPLOY_PATH`).

---

## Live-Data Security Reminders
1. Immediately change `INITIAL_STAFF_PASSWORD`, `JWT_SECRET_KEY`, and `SA_PASSWORD` before putting live patient data in.
2. Always serve behind **HTTPS** (`docker-compose.prod.yml`).
3. Schedule daily automated backups of the `mssql_data` volume (`.bak`) to an encrypted offsite location, and test restoring periodically.

## Patient Movement Management

Authenticated staff can record temporary patient
departures and returns during an active admission.

### Features

- Temporary departure tracking
- Patient return tracking
- Current recorded patient presence
- Timestamped movement history
- Duplicate movement prevention
- SQL Server transaction locking
- Bed reservation during temporary departures
- Audit logging

### API Endpoint

POST /api/admissions/{admission_id}/movements

Supported movement types:

- Temp Out
- Returned

Only admitted patients with an occupied bed assignment
can have movements recorded.

Temporary departures do not release assigned beds.
The admission remains active until staff complete
the discharge workflow.

## Hospital Dashboard

The authenticated staff dashboard provides an
operational overview of hospital resources,
patient admissions and movement activity.

### Features

- Registered patient statistics
- Pending and active admission counts
- Doctor availability
- Hospital bed occupancy metrics
- Temporary patient departure tracking
- Pending admission queue
- Recent patient activity
- Manual dashboard refresh

### API Endpoint

GET /api/dashboard/summary

The dashboard aggregates data from existing hospital
database tables using SQLAlchemy queries.

Today's registration counts use UTC day boundaries.

Temporary patient departures do not reduce active
admission or occupied bed counts.

Discharge analytics will be introduced separately
when discharge management is implemented.
