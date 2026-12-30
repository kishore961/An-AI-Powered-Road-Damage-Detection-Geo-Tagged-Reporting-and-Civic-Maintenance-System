# RoadCare AI – Deployment Guide

> **Note:** No external deployment has been executed automatically. Review this checklist and obtain explicit approval before provisioning cloud resources or setting production secrets.

---

## 1. Pre-Deployment Security & Readiness Checklist

- [ ] Set a strong random `JWT_SECRET_KEY` (≥ 48 random bytes) in your host's environment variables (never commit `.env`).
- [ ] Set `APP_ENV=production` and `DEBUG=false`.
- [ ] Set `CORS_ORIGINS` strictly to your real HTTPS frontend domain(s) (no `*` wildcard).
- [ ] Serve BOTH frontend and backend over **HTTPS** (required by browsers for `navigator.geolocation` and `getUserMedia` camera capture on non-localhost origins).
- [ ] Configure **Cloudinary** (`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`) so uploaded images persist outside ephemeral server disks.
- [ ] Place trained `road_damage_yolov8.pt` weights in `backend/models_weights/` (and install `ultralytics` + `torch`) if enabling live AI detection. See `ai_training/TRAINING_GUIDE.md`.
- [ ] Schedule automated PostgreSQL backups.

---

## 2. Database Deployment (PostgreSQL)

Recommended managed providers: **Neon**, **Supabase**, **Render PostgreSQL**, or **Railway PostgreSQL**.

1. Create a PostgreSQL 16+ database named `roadcare_db`.
2. Run the schema script against the new database:
   ```bash
   psql "$PRODUCTION_DATABASE_URL" -f database/schema/001_init_schema.sql
   ```
3. Verify all 5 tables exist: `users`, `road_reports`, `damage_detections`, `maintenance_records`, `admin_logs`.
4. Format your SQLAlchemy URL with the `psycopg` driver:
   ```env
   DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/roadcare_db?sslmode=require
   ```

---

## 3. Backend Deployment (FastAPI – Render / Railway / Fly.io)

- **Root directory:** `backend`
- **Python version:** `3.12`
- **Build command:**
  ```bash
  pip install -r requirements.txt
  ```
- **Start command:**
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```
- **Health check path:** `/health/db`
- **Required environment variables:**
  - `APP_NAME=RoadCare AI`
  - `APP_ENV=production`
  - `DEBUG=false`
  - `API_V1_PREFIX=/api/v1`
  - `DATABASE_URL=...`
  - `JWT_SECRET_KEY=...`
  - `JWT_ALGORITHM=HS256`
  - `ACCESS_TOKEN_EXPIRE_MINUTES=60`
  - `CORS_ORIGINS=https://your-frontend-domain.com`
  - `MAX_UPLOAD_SIZE_MB=10`
  - `ALLOWED_IMAGE_TYPES=image/jpeg,image/png,image/webp`
  - `CLOUDINARY_CLOUD_NAME=...`
  - `CLOUDINARY_API_KEY=...`
  - `CLOUDINARY_API_SECRET=...`
  - `CLOUDINARY_FOLDER=roadcare_ai`
  - `YOLO_MODEL_PATH=models_weights/road_damage_yolov8.pt`
  - `YOLO_CONFIDENCE_THRESHOLD=0.25`

---

## 4. Creating the First Production Admin Account Safely

Public `/api/v1/auth/register` **always** assigns `role='user'`. After your first administrator registers normally via the app, promote them once via PostgreSQL (never hardcode admin passwords in source code!):

```sql
UPDATE users
SET role = 'admin'
WHERE email = 'your-admin@example.com';
```

Then sign in through `/admin/login`.

---

## 5. Frontend Deployment (React 18 + Vite – Vercel / Netlify)

- **Root directory:** `frontend`
- **Build command:** `npm run build`
- **Output directory:** `dist`
- **Environment variable:**
  ```env
  VITE_API_BASE_URL=https://your-backend-domain.com/api/v1
  ```
- **SPA Routing rewrite** (so refreshing `/my-reports` or `/admin/dashboard` works):
  - **Vercel:** create `frontend/vercel.json`:
    ```json
    {
      "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
    }
    ```
  - **Netlify:** create `frontend/public/_redirects`:
    ```text
    /* /index.html 200
    ```

---

## 6. Post-Deployment Smoke Checks

1. `GET https://your-backend/health` → `{"status":"ok"}`
2. `GET https://your-backend/health/db` → `connected: true`, all 5 tables present
3. Register citizen, log in, update `/profile`, upload image, submit report with real GPS
4. Log in via `/admin/login`, verify report, schedule maintenance, export CSV, check `admin_logs`
