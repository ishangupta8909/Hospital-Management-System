# Hospital Management System — Current implementation and launch checklist

The core admission workflow is implemented for a small clinic or nursing home. Use synthetic patient data for testing. Clinic approval, production configuration and recovery testing remain open.

## 1. Current workflow

| Browser route | What users can do |
| --- | --- |
| `/`, `/admit` | Start a public admission without logging in. Enter patient and emergency contacts, medical details and preferences. Accept the consent declaration and enter the signer's name and relationship. |
| `/staff/login`, `/staff` | Sign in with the shared staff password. Review pending requests, doctor availability, bed occupancy, daily counts and recent movements. |
| `/staff/admissions`, `/staff/admissions/:id` | Search and filter admissions, review consent, approve or reject a request, record movements and discharge a patient. |
| `/staff/doctors` | Manage doctors, departments, weekly schedules and live status (`Available`, `In Consultation`, `On Leave`). |
| `/staff/wards` | Create wards and beds and review occupancy. Room numbers belong to beds. |
| `/staff/settings` | Edit the clinic profile and versioned consent text, change the staff password and inspect audit logs. |

### Admission and bed assignment

1. The form loads choices from `GET /api/public/metadata`. Submitting to `POST /api/public/admissions` creates a patient and a `Pending` admission, records a `Check-In` and returns a UHID and admission number. Preferences do not reserve a bed.
2. Staff review the request. Rejection ends the workflow as `Rejected`. Approval assigns a doctor and an available bed, marks the bed `Occupied` and changes the admission to `Admitted`.
3. Staff can log `Temp Out`, `Returned` and `Check-In` events. A temporary absence keeps the bed assigned.
4. Discharge requires a final diagnosis. Staff can record treatment, medications, condition and follow-up details. The admission becomes `Discharged` and the bed immediately becomes `Available`.

## 2. Architecture and data

- [React routes](frontend/src/App.tsx) and the [TypeScript API client](frontend/src/api/client.ts) connect the Vite frontend to FastAPI. [Nginx](docker/nginx.conf) serves the frontend and forwards `/api/` requests to the API.
- [FastAPI](backend/app/main.py) uses Pydantic validation and SQLAlchemy. Staff authentication uses bcrypt and a JWT cookie. Login and public admission submissions have in-memory rate limits.
- [Development Compose](docker-compose.yml) runs SQL Server 2022 Express with the `mssql_data` volume. The API connects via pyodbc and ODBC Driver 18. [Startup](backend/start.py) ensures the database exists and runs Alembic migrations. [Seeding](backend/app/services/seed.py) initializes clinic settings and sample data.

The [models](backend/app/models/models.py) and [initial migration](backend/alembic/versions/0001_initial_schema.py) define ten tables.

| Area | Tables |
| --- | --- |
| Clinic configuration and activity | `app_settings`, `audit_logs` |
| Doctor availability | `departments`, `doctors`, `doctor_schedules` |
| Capacity | `wards`, `beds` |
| Patient history | `patients`, `admissions`, `patient_movements` |

[Identifier generation](backend/app/services/ids.py) uses separate configurable prefixes, the UTC year and a sequence padded to at least four digits.

## 3. Run locally

From the project root, use Docker Compose with Linux containers. Create a local configuration only if one does not already exist.

```sh
test -f .env || cp .env.example .env
```

Set `SA_PASSWORD`, `JWT_SECRET_KEY` and `INITIAL_STAFF_PASSWORD` in `.env` before first startup. Leave `DATABASE_URL` empty for the bundled SQL Server. Keep secrets out of version control. Change an existing staff password through Settings.

```sh
docker compose up -d --build
docker compose ps
curl -fsS http://localhost:8080/api/health
```

Allow time for SQL Server and migrations. If the health check fails, inspect `docker compose logs db api web`. Open [patient intake](http://localhost:8080/admit) or [staff login](http://localhost:8080/staff/login). Development exposes the web app on port 8080 and binds SQL Server to loopback on port 1433. Stop with `docker compose down` to retain the database volume.

## 4. Verification and deployment

[CI](.github/workflows/ci.yml) runs on pushes and pull requests targeting `main`. To reproduce the checks from the root, use an activated Python 3.12 virtual environment and Node.js 22.

```sh
(cd backend && python -m pip install -r requirements-dev.txt && ruff check app tests && pytest)
(cd frontend && npm ci && npm run lint && npm run build)
```

The [backend tests](backend/tests) cover public metadata and submission, doctors and wards, and admission through discharge. They use SQLite. Repeat the workflow against SQL Server, including simultaneous requests for the same bed and concurrent ID generation.

[CD](.github/workflows/cd.yml) publishes API and web images to GHCR on pushes to `main`, `v*` tags and manual runs. Only tags and manual runs trigger the production job. It pulls source on the server and rebuilds with Compose. Verify the deployed commit because the SSH script does not check out the triggering tag.

The [production overlay](docker-compose.prod.yml) removes direct web and database port bindings, enables secure cookies and adds [Caddy](docker/Caddyfile) on ports 80 and 443. Set `DOMAIN` and `CORS_ORIGINS` for the target site. Configure the GitHub `production` environment, reviewers and secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY` and `DEPLOY_PATH`. Missing host or key causes the SSH step to skip deployment.

## 5. Remaining work before live use

### Confirm the remaining feature scope

- [ ] Decide whether checkbox consent with typed signer details is sufficient or a drawn signature is required.
- [ ] Confirm whether ID and insurance uploads are required. If retained, implement file validation, private storage, authenticated retrieval, audit logging and retention controls.
- [ ] Approve templates and implement admission and discharge PDFs. The current application stores discharge details without generating PDFs.
- [ ] Decide whether to add a correction queue, bed transfers or a cleaning step before bed reuse.

### Pilot and operational checks

- [ ] Replace sample data and verify clinic settings, consent wording, schedules and bed labels with staff.
- [ ] Test approval, rejection, temporary absence and discharge on clinic devices. Verify the next kiosk user cannot retrieve the previous submission. Add an idle reset.
- [ ] Test unauthenticated access, session expiry and rate limits behind the proxy. Review shared-password accountability, audit coverage and database permissions. Compose currently uses `sa`.
- [ ] Validate HTTPS and network exposure. Schedule encrypted off-host database backups and demonstrate a restore. Include private files if uploads are added.
- [ ] Rehearse deployment and rollback, confirm the release revision and health check, and obtain clinic sign-off.

## 6. Clinic decisions and inputs

Use this checklist to confirm clinic policy and future features. Examples and proposed fields below are suggestions for review.

### A. Clinic Identity & Branding (for UI & PDFs)
- **Official clinic / nursing home name:** `______________________`
- **Address:** `______________________`
- **Phone / WhatsApp / Email:** `______________________`
- **Registration / License number (printed on PDF header):** `______________________`
- **Logo file** (PNG/SVG if available): `Yes / No`
- **Brand color preference (optional):** `______________________`

### B. Doctors & Schedules
- **Departments / specializations list:** (e.g., General Medicine, Pediatrics, Gynecology...) `______________________`
- **Approximate number of doctors:** `______`
- **Doctor fields you want stored:** (default: Name, Specialization, Department, Qualification, Registration No., Phone, Consultation Fee [optional], Photo [optional], Weekly Shift Hours, Live Status) `______________________`
- **Sample weekly schedule format:** (e.g., `Mon–Sat: 10:00 AM–1:00 PM & 5:00 PM–8:00 PM`) `______________________`
- **Can a patient see doctor consultation fees / shift timings on the admission form?** `Yes / No`

### C. Wards, Rooms & Beds
- **List of ward types & bed counts:**
  - Example: `General Ward (Beds G1–G10)`, `Semi-Private (Rooms 101–104, 2 beds each)`, `Private (Rooms 201–205)`, `ICU (I1–I2)`
  - Your layout: `______________________`
- **Should bed/room daily rates be stored or shown?** `Yes / No`
- **Do you want a `"Cleaning"` status after discharge before a bed becomes `"Available"` again?** `Yes (recommended) / No`

### D. Self-Service Admission Form & Consent
- **Proposed clinic requirements** (compare with the current form and confirm):
  - Full name, DOB/Age, Gender, Phone, Address — *Mandatory*
  - Blood group, Email — *Optional*
  - Emergency contact (Name, Relationship, Phone) — *Mandatory*
  - Reason for admission / symptoms — *Mandatory*
  - Known allergies, current medications, chronic conditions — *Optional (with "None" checkbox)*
  - Preferred attending doctor & ward type — *Optional*
  - ID Proof upload (e.g., Aadhaar/Passport/Driving License) — `Mandatory / Optional`
  - Insurance card upload — `Optional / Hide if not used`
  - Patient vs. Guardian/Attendant signature — *Should the signer specify Name & Relationship if signing on behalf of a patient?* `Yes / No`
- **Admission language(s):** English only, or also Hindi / regional language? `______________________`
- **Exact legal consent / declaration text** to show above the signature box: *(paste text or write "draft a standard template for our doctor/lawyer to review")* `______________________`

### E. Admission & Discharge Workflows + PDFs
- **How will patients access `/admit`?**
  - Clinic tablet/kiosk on local Wi-Fi only
  - Public link / QR code patients open on their own phones
  - Both
- **Patient ID (UHID) & Admission ID format:** (e.g., `CLN-2026-0001` and `ADM-2026-0001`) `______________________`
- **What must appear on the Printable Admission Form PDF?** (default: Clinic header, UHID, Admission No., patient info, emergency contact, medical info, assigned doctor & bed, consent text, signature image, staff approval timestamp; paper size **A4** or Letter?) `______________________`
- **What must appear on the Printable Discharge Summary PDF?** (default: Clinic header, patient info, admit/discharge date & time, attending doctor, final diagnosis, treatment summary, discharge medications table, follow-up date & instructions, doctor/staff signature line) `______________________`
- **Should staff use the existing temporary Out and Return events for external visits?** `Yes / No`
- **Existing paper admission form or discharge slip** (if you have a photo/PDF, share it so we can match it closely): `Yes / No`

### F. Security, Compliance & Backups
- **Country / state where the clinic operates** (helps align retention & privacy expectations): `______________________`
- **How long should patient records & uploaded ID proofs be retained?** (verify locally with your legal/medical advisor; e.g., 3–7 years) `______________________`
- **Are you hosting:**
  - Locally on a clinic server / PC running Docker (specify OS: Windows/Linux, RAM, storage)
  - Cloud VM (provider + region, e.g., Azure Central India, AWS Mumbai, DigitalOcean Bangalore)
  - Undecided for now
- **Do you already have a domain name** (e.g., `hms.yourclinic.com`)? `Yes / No`
- **Where should automated daily backups go?** (e.g., external HDD, S3/Azure Blob/Google Cloud Storage bucket) `______________________`

### G. GitHub & CI/CD
- **GitHub repository URL** (or private repo name to create): `______________________`
- **Container registry preference:** GitHub Container Registry (`ghcr.io` — recommended) / Docker Hub / Other: `______________________`
- **Who should approve production deployments in GitHub?** `______________________`
- **Server OS & access method for CD** (e.g., self-hosted GitHub runner inside clinic PC, or SSH key to cloud VM): `______________________`
