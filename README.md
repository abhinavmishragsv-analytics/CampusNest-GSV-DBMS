# CampusNest — GSV Hostel & Common Mess Management

CampusNest is a role-based web application for hostel/room information, a shared common-mess menu, individual food-item reviews and complaint routing at Gati Shakti Vishwavidyalaya.

## Final project scope

- Student, Admin, Mess Manager and Warden roles.
- Student onboarding against administrator-imported GSV student records.
- Hostel directory, room occupancy and staff-only resident rosters.
- One common mess for all hostel residents; no mess plans, subscriptions or opt-out choices.
- Daily, weekly and monthly menu views; Mess Manager/Admin can import a monthly workbook and manage menu items.
- Students can submit one editable 1–5 rating with an optional comment per menu item.
- Mess Manager sees food complaints and food reviews; Warden sees non-food residence complaints; Admin has cross-campus access.
- Backend authorization and student-data scoping.

**Explicit exclusions:** billing, invoices, payments, mess plans/subscriptions and meal attendance/check-in are not part of this release. GSV's existing meal-attendance system remains authoritative; CampusNest does not duplicate it.

## Technology

- React + TypeScript + Vite
- FastAPI + Python + SQLAlchemy
- MySQL 8.4
- Docker Compose
- JWT authentication and Argon2 password hashing

## Folder structure

```text
CampusNest-Final/
├── backend/                 # FastAPI application, models, schemas and tests
├── frontend/                # React + TypeScript application
├── database/
│   ├── schema.sql           # MySQL DDL for the simplified schema
│   └── reports.sql          # Demonstration SELECT/JOIN/aggregate/subquery/DML queries
├── docs/
│   ├── ER_DIAGRAM.md
│   ├── SYSTEM_DESIGN.md
│   └── TEST_PLAN.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## Requirements

- Docker Desktop (Windows/macOS) or Docker Engine + Docker Compose plugin.
- For manual development: Python 3.11+ and Node.js 20+.
- A MySQL 8.4 database if not using Compose.

## Windows PowerShell: create your local `.env`

The source package intentionally contains `.env.example`, not a real `.env` file. From this project folder, run `Copy-Item .env.example .env`, then edit `.env` and replace all placeholder values before starting Docker Compose. Keep `.env` private and do not include it in the submission ZIP. See `ENV_SETUP_WINDOWS.txt` for the same steps.

## Run with Docker Compose (recommended)

1. Copy `.env.example` to `.env`.
2. Set strong, unique values for `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `JWT_SECRET` and `BOOTSTRAP_ADMIN_PASSWORD`.
3. Keep `.env` private; do not commit it or include it in the submission ZIP.
4. From the project root, run:

```bash
docker compose up --build -d
docker compose ps
```

5. Open:
   - Frontend: http://localhost:5173
   - API documentation: http://localhost:8000/docs
   - Health check: http://localhost:8000/api/health

To stop containers without deleting the database volume:

```bash
docker compose down
```

**Do not use `docker compose down -v` unless you intentionally want to delete the local database volume.**

## Environment configuration

See `.env.example` for variable names. Configure the bootstrap administrator with `BOOTSTRAP_ADMIN_EMAIL` (default `admin@gsv.ac.in`) and a strong `BOOTSTRAP_ADMIN_PASSWORD`. Do not put actual secrets in source control or the submission ZIP. For deployment, set `CORS_ORIGINS` to the exact deployed frontend origin and use a managed database with private credentials.

## Student and staff onboarding

1. Admin signs in using the bootstrap account.
2. Admin imports the authorized student/hostel workbook from the Students area. Import only the minimum records required for the demo/submission.
3. A student creates an account using the matching official `@gsv.ac.in` email and enrollment number from the imported record.
4. Admin creates Mess Manager and Warden accounts; staff activate them with the invitation code shared privately.
5. Users sign in through the same login page. Students cannot self-select privileged roles.

Do not include the real student workbook or production student records in a public repository or public deployment. Use synthetic/demo records for a faculty demonstration unless the university has explicitly authorized the use and exposure of the real records.

## Manual development (without Docker)

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL="mysql+pymysql://campusnest:YOUR_PASSWORD@localhost:3306/campusnest"
$env:JWT_SECRET="replace-with-a-long-random-secret"
$env:CORS_ORIGINS="http://localhost:5173"
uvicorn app.main:app --reload --port 8000
```

Create the database first, or execute `database/schema.sql` against MySQL. The application also creates missing tables from the SQLAlchemy metadata at startup for local development. Existing local volumes from older CampusNest builds may retain unused legacy tables; this release does not map or expose them, and it does not automatically drop existing data. A fresh database created from `database/schema.sql` contains only the eight simplified entities.

### Frontend (separate terminal)

```powershell
cd frontend
npm install
npm run dev
```

Vite uses `http://localhost:8000` as the API by default. Set `VITE_API_URL` if the API is hosted elsewhere.

## Database design and SQL

- ER diagram and cardinalities: `docs/ER_DIAGRAM.md`.
- Relational schema and design notes: `docs/SYSTEM_DESIGN.md`.
- MySQL table creation statements: `database/schema.sql`.
- Synthetic reference rows for hostel/room/menu setup: `database/sample_data.sql`.
- Meaningful SQL query examples: `database/reports.sql`.
- Normalization explanation: `docs/NORMALIZATION.md`.

The simplified database has eight core tables: `users`, `students`, `hostels`, `rooms`, `room_allocations`, `menu_items`, `complaints` and `feedback`. Foreign keys preserve referential integrity; unique and check constraints enforce key business rules. The feedback table enforces one rating per student/menu-item pair and a 1–5 rating range.

## Run automated tests

```powershell
cd backend
pip install -r requirements.txt
pytest -q
```

Tests use an isolated SQLite database. They cover authentication, student onboarding, complaint routing, menu feedback and role access. The production/local Compose database is MySQL.

## Important API routes

| Method | Route | Access |
|---|---|---|
| POST | `/api/auth/login` | GSV accounts |
| POST | `/api/auth/signup` | Student signup against imported record |
| POST | `/api/auth/staff-signup` | Invited Mess Manager/Warden |
| GET | `/api/student/dashboard` | Student |
| GET | `/api/hostels` | Authenticated; resident names only for Warden/Admin |
| GET | `/api/mess/menu` | Authenticated |
| POST | `/api/mess/menu` | Mess Manager/Admin |
| PATCH / DELETE | `/api/mess/menu/{id}` | Mess Manager/Admin |
| POST | `/api/mess/menu/import-monthly` | Mess Manager/Admin |
| GET / POST | `/api/complaints` | Authenticated / Student creates |
| PATCH | `/api/complaints/{id}` | Warden/Mess Manager/Admin with category scope |
| POST | `/api/feedback` | Student |
| GET | `/api/mess/reviews` | Mess Manager/Admin |
| GET | `/api/admin/analytics` | Warden/Mess Manager/Admin |
| POST | `/api/admin/import-students` | Admin |
| POST | `/api/admin/staff` | Admin |

## Security and deployment notes

- Never publish `.env`, database credentials, JWT secrets, admin passwords or real student spreadsheets.
- Deploy with a separate demo database containing synthetic records; do not expose imported student personal data publicly.
- Keep API authentication enabled and restrict CORS to the deployed frontend origin.
- MySQL is not published on the host port in the supplied Compose file; the backend connects over the private Compose network.
- Browser local storage is used for the coursework JWT. A production-grade deployment should consider HttpOnly secure cookies, CSRF protections and token rotation.
- `create_all` is used for coursework startup convenience. Use versioned migrations (e.g. Alembic) for ongoing production schema changes.

## References

- FastAPI documentation: https://fastapi.tiangolo.com/
- SQLAlchemy documentation: https://docs.sqlalchemy.org/
- MySQL 8.4 Reference Manual: https://dev.mysql.com/doc/refman/8.4/en/
- React documentation: https://react.dev/
- Vite documentation: https://vite.dev/
