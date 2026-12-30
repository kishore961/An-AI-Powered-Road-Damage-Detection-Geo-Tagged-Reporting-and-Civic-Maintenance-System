# RoadCare AI

**AI-Powered Road Damage Detection, Geo-Tagged Reporting and Civic Maintenance System**

A full-stack smart-city web application that enables citizens to report potholes, cracks, and road surface defects with real GPS coordinates and AI-assisted detection, while giving municipal administrators verification, maintenance tracking, audit logging, and analytics tools.

---

## Core Modules

1. **User Management & Security** — Registration, User/Admin login, Argon2id password hashing, HS256 JWT authentication, self-service profile editing, and strict RBAC.
2. **Road Image & Geo-Tagged Data** — 4-layer secure image upload validation (MIME, size, magic bytes, UUID filename), live browser camera capture, Cloudinary integration (with honest local-dev fallback), Browser Geolocation API (never invents coordinates), and OpenStreetMap/Leaflet maps.
3. **AI Road Damage Detection** — OpenCV preprocessing (resize, brightness/blur quality metrics, LAB CLAHE, bilateral denoise), bounding-box annotation, documented physical severity assessment strictly separate from model confidence (`bbox_area_class_weighted_v1`), and honest `missing_weights` handling when `road_damage_yolov8.pt` is absent.
4. **Reports, Maintenance & Administration** — Citizen complaint submission/tracking/timeline, admin user & complaint management, maintenance work-order CRUD, immutable `admin_logs` audit trail, Recharts analytics dashboard, and formula-injection-safe CSV export.

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 18, Vite 6, Bootstrap 5, React Router DOM 6, Axios, Lucide React, Leaflet / React-Leaflet 4, Recharts 2 |
| **Backend** | Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2, Pydantic 2, `psycopg` 3, Argon2id (`pwdlib`), PyJWT |
| **Database** | PostgreSQL 17 (`users`, `road_reports`, `damage_detections`, `maintenance_records`, `admin_logs`) |
| **AI / Vision** | OpenCV (`opencv-python-headless`), NumPy, YOLOv8 (`ultralytics` optional until trained weights deployed) |
| **Maps & Storage** | OpenStreetMap, Leaflet, Browser Geolocation API, Cloudinary (optional with local fallback) |

---

## Project Structure

```text
roadcare/
├── backend/
│   ├── app/
│   │   ├── ai/                # OpenCV preprocessing, severity heuristic, YOLOv8 wrapper
│   │   ├── api/v1/endpoints/  # health, auth, users, uploads, map, ai, reports, admin, analytics
│   │   ├── core/              # Settings, Argon2id/JWT security, structured exception handlers
│   │   ├── db/                # SQLAlchemy Base, PostgreSQL session (auto libpq.dll on Windows), test_db
│   │   ├── models/            # 5 PostgreSQL ORM models
│   │   ├── schemas/           # Pydantic request/response contracts
│   │   └── services/          # 4-layer image validation + Cloudinary/local fallback
│   ├── models_weights/        # Place trained road_damage_yolov8.pt here (gitignored)
│   ├── tests/                 # Automated Phase 3–12 live integration tests
│   ├── uploads/               # Local dev fallback storage (gitignored)
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/               # Axios API client & domain modules
│   │   ├── components/        # Navbar, Footer, Responsive Sidebar, Badges, Map Icons
│   │   ├── context/           # AuthContext (JWT hydration via /auth/me)
│   │   ├── hooks/             # useGeolocation (real coords only)
│   │   ├── pages/             # public/, user/, admin/, common/
│   │   ├── routes/            # ProtectedRoute (citizen & admin RBAC)
│   │   └── styles/            # Navy/teal/green smart-city theme.css
│   ├── .env.example
│   └── package.json
├── database/schema/           # 001_init_schema.sql & SETUP_GUIDE.md
├── ai_training/               # TRAINING_GUIDE.md (RDD2022/Roboflow, annotation, training, eval)
├── docs/                      # API_REFERENCE.md, DEPLOYMENT_GUIDE.md, GITHUB_SETUP_GUIDE.md
├── DEVELOPMENT_STATUS.md      # Complete 13-phase verification report
└── .gitignore
```

---

## Local Quick Start (Windows PowerShell)

### 1. Database Setup
See [database/schema/SETUP_GUIDE.md](./database/schema/SETUP_GUIDE.md) to install PostgreSQL 17 + pgAdmin 4, create `roadcare_db`, run `001_init_schema.sql`, and set your password in `backend\.env`.

### 2. Run Backend (FastAPI)
```powershell
cd C:\Users\kisho\OneDrive\Desktop\roadcare\backend
.\.venv\Scripts\python.exe -m app.db.test_db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open interactive Swagger docs at `http://127.0.0.1:8000/docs`.

### 3. Run Frontend (React 18 + Vite)
```powershell
cd C:\Users\kisho\OneDrive\Desktop\roadcare\frontend
npm.cmd run dev
```
Open the app at `http://127.0.0.1:5173`. *(Use `npm.cmd` if PowerShell execution policy blocks `npm.ps1`.)*

---

## Running Automated Tests

All 9 live regression suites (Phases 3–12) passed (`114` checks, `0` failures) against PostgreSQL 17:

```powershell
cd C:\Users\kisho\OneDrive\Desktop\roadcare\backend
.\.venv\Scripts\python.exe tests\test_phase3_api.py
.\.venv\Scripts\python.exe tests\test_phase4_auth.py
.\.venv\Scripts\python.exe tests\test_phase6_profile.py
.\.venv\Scripts\python.exe tests\test_phase7_uploads.py
.\.venv\Scripts\python.exe tests\test_phase8_map.py
.\.venv\Scripts\python.exe tests\test_phase9_ai.py
.\.venv\Scripts\python.exe tests\test_phase10_reports.py
.\.venv\Scripts\python.exe tests\test_phase11_admin.py
.\.venv\Scripts\python.exe tests\test_phase12_analytics.py
```

---

## Documentation

- [API Reference](./docs/API_REFERENCE.md)
- [Database Setup Guide](./database/schema/SETUP_GUIDE.md)
- [AI Training & Severity Guide](./ai_training/TRAINING_GUIDE.md)
- [Deployment Guide](./docs/DEPLOYMENT_GUIDE.md)
- [Git & GitHub Setup Guide](./docs/GITHUB_SETUP_GUIDE.md)
- [Development Status Report](./DEVELOPMENT_STATUS.md)

---

## Honest Implementation Notes & Security

- **Secrets:** Never commit `backend/.env` or `frontend/.env`. Only `.env.example` templates are tracked.
- **YOLOv8 Model Weights:** `backend/models_weights/road_damage_yolov8.pt` is not bundled. Until trained weights are deployed, `/api/v1/ai/*` explicitly returns `missing_weights` with empty detections (never fabricates predictions).
- **Physical Severity vs. Confidence:** Model confidence (`confidence_score`) is **never** used as physical damage severity. See `backend/app/ai/severity.py` and `ai_training/TRAINING_GUIDE.md`.
- **Cloudinary:** When credentials are not configured in `backend/.env`, image uploads honestly save to local development fallback storage (`backend/uploads/`) and report `storage_provider: "local"`.
- **GPS:** Coordinates are strictly read from the Browser Geolocation API with user permission. If skipped or denied, `latitude` and `longitude` remain `NULL`.
