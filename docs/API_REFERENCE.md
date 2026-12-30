# RoadCare AI – REST API Reference

**Base URL (Local Dev):** `http://127.0.0.1:8000`
**API v1 Prefix:** `/api/v1`
**Interactive Swagger UI:** `http://127.0.0.1:8000/docs`
**OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

## Authentication Header

Protected routes require a signed JWT Bearer token issued by `/api/v1/auth/register`, `/api/v1/auth/login`, or `/api/v1/auth/admin/login`:

```http
Authorization: Bearer <access_token>
```

## Standard Error Envelope

All handled errors (`4xx`/`5xx`) return a consistent JSON structure without leaking tracebacks or credentials:

```json
{
  "success": false,
  "error": {
    "code": "HTTP_404",
    "message": "Not Found",
    "details": null
  },
  "path": "/api/v1/example",
  "timestamp": "2026-12-30T11:16:00.000000+00:00"
}
```

---

## 1. Meta & Health

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/` | Public | Root API metadata |
| `GET` | `/api/v1/` | Public | API v1 metadata |
| `GET` | `/health` | Public | FastAPI liveness check |
| `GET` | `/api/v1/health` | Public | Versioned liveness check |
| `GET` | `/health/db` | Public | Live PostgreSQL check + all 5 required tables verification |
| `GET` | `/api/v1/health/db` | Public | Versioned PostgreSQL readiness check |

---

## 2. Authentication & RBAC (`/api/v1/auth`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/v1/auth/register` | Public | Register citizen (`role` forced to `'user'`; Argon2id hash; returns JWT + user) |
| `POST` | `/api/v1/auth/login` | Public | Citizen/user login (returns JWT + user) |
| `POST` | `/api/v1/auth/admin/login` | Public | Admin login (strictly requires `role='admin'`; logs `ADMIN_LOGIN` to `admin_logs`) |
| `GET` | `/api/v1/auth/me` | Bearer | Return authenticated user profile |
| `GET` | `/api/v1/auth/admin/verify` | Admin | Confirm admin JWT & role |
| `POST` | `/api/v1/auth/logout` | Bearer | Acknowledge stateless JWT logout (client discards token) |

---

## 3. User Profile & Dashboard (`/api/v1/users`)

All endpoints strictly scope to `current_user.id`. No `/users/{id}` IDOR routes exist for regular users.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/users/me` | Bearer | Return signed-in user's profile (no `hashed_password`) |
| `PUT` | `/api/v1/users/me` | Bearer | Update `full_name`, `phone`, `address`, `city` only (`extra="forbid"` rejects `role`, `is_active`, `email`, `id` with `422`) |
| `POST` | `/api/v1/users/me/change-password` | Bearer | Verify current Argon2id password and replace with new Argon2id hash |
| `GET` | `/api/v1/users/me/dashboard` | Bearer | Real PostgreSQL counts, status breakdown, latest 5 owned reports, profile completion % |

---

## 4. Image Uploads (`/api/v1/uploads`)

4-layer validation: declared MIME type (`image/jpeg`, `image/png`, `image/webp`), streamed size (`<= 10 MB`), magic-byte signature verification, and UUID filename sanitization.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/uploads/config` | Bearer | Upload limits + active storage provider (`cloudinary` or honest `local` fallback) |
| `POST` | `/api/v1/uploads/image` | Bearer | `multipart/form-data` (`file`, `source`: `upload` \| `camera`) |

---

## 5. GPS & OpenStreetMap (`/api/v1/map`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/map/locations` | Bearer | Optional `?status=<status>`. Returns ONLY real geo-tagged reports (`latitude`/`longitude` non-null). Citizens see own; admins see all. Excludes PII. |

---

## 6. AI Detection & Monitoring (`/api/v1/ai`)

When `backend/models_weights/road_damage_yolov8.pt` is absent, detection explicitly returns `ai_status: "missing_weights"` and `detections: []` (never fabricates detections). Physical severity (`bbox_area_class_weighted_v1`) is computed strictly without `confidence_score`.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/ai/status` | Bearer | Live model weights status, OpenCV version, confidence threshold, documented severity formula |
| `POST` | `/api/v1/ai/detect` | Bearer | `multipart/form-data` (`file`, optional `report_id`). Real OpenCV preprocessing + YOLOv8 inference or honest `missing_weights` |
| `GET` | `/api/v1/ai/admin/monitoring` | Admin | Live model status + real PostgreSQL aggregates by `ai_status`, `damage_type`, `severity`, avg confidence |

---

## 7. Road Damage Reports (`/api/v1/reports`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/v1/reports` | Bearer | `multipart/form-data`: image + `title`, optional `description`/`address`/`landmark`, optional real GPS pair (`latitude` & `longitude` together or both omitted). Persists to `road_reports` + `damage_detections`. |
| `GET` | `/api/v1/reports/me` | Bearer | List signed-in user's reports (`?search=`, `?status=`) |
| `GET` | `/api/v1/reports/{report_id}` | Owner/Admin | Full report details, detections, and `maintenance_timeline` (`403` for other citizens) |
| `PATCH` | `/api/v1/reports/{report_id}` | Owner | Edit `title`/`description`/`location_address`/`landmark` only while `status='submitted'` (`extra="forbid"`) |

---

## 8. Administration & Maintenance (`/api/v1/admin`)

Every endpoint enforces `require_admin` (`401` unauthenticated, `403` citizen). Every mutating action writes an immutable entry to `admin_logs`.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/admin/overview` | Admin | Real KPI overview, recent reports, recent `admin_logs` |
| `GET` | `/api/v1/admin/users` | Admin | List users (`?search=`, `?role=`) with `report_count` (never exposes `hashed_password`) |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Admin | Toggle `is_active` or `role` (blocks self-deactivation/self-demotion with `409`) |
| `GET` | `/api/v1/admin/reports` | Admin | List all complaints (`?search=`, `?status=`, `?severity=`) |
| `PATCH` | `/api/v1/admin/reports/{report_id}` | Admin | Verify complaint / update `status`, `priority`, `admin_notes` (auto-sets `verified_at`, `resolved_at`) |
| `GET` | `/api/v1/admin/maintenance` | Admin | Full maintenance history (`?status=`, `?report_id=`) |
| `POST` | `/api/v1/admin/maintenance` | Admin | Create repair work order |
| `PATCH` | `/api/v1/admin/maintenance/{record_id}` | Admin | Update work order (auto-sets `started_at`/`completed_at`) |
| `DELETE` | `/api/v1/admin/maintenance/{record_id}` | Admin | Delete work order (logged to `admin_logs`) |
| `GET` | `/api/v1/admin/logs` | Admin | Read-only immutable audit logs (`?limit=50`) — no edit/delete routes exist |

---

## 9. Analytics & CSV Export (`/api/v1/admin/analytics`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/admin/analytics/summary` | Admin | Real PostgreSQL KPIs, status/severity/AI/type/maintenance breakdowns, daily report counts |
| `GET` | `/api/v1/admin/analytics/export/reports.csv` | Admin | Optional `?status=`. Formula-injection-safe CSV download; logs `EXPORT_REPORTS_CSV` to `admin_logs` |
