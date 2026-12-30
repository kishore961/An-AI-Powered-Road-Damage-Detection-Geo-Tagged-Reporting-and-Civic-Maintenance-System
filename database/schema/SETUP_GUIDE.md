# Phase 2 – PostgreSQL & pgAdmin 4 Setup Guide (Windows)

This guide explains how to install PostgreSQL locally on Windows, create `roadcare_db`, apply the 5-table schema, and verify connectivity from FastAPI/SQLAlchemy.

## Table Relationships (Entity-Relationship Summary)

```text
users (1) ──────────< road_reports (N)          [user_id: citizen who submitted]
users (1) ──────────< road_reports (N)          [verified_by: admin who verified, nullable]
road_reports (1) ───< damage_detections (N)     [report_id: 0..N YOLOv8 bounding boxes]
road_reports (1) ───< maintenance_records (N)   [report_id: repair history / work orders]
users (1) ──────────< maintenance_records (N)   [created_by & assigned_to_user_id]
users (1) ──────────< admin_logs (N)            [admin_id: audit trail of admin actions]
```

### Why the schema is designed this way
1. **`users`**: Stores citizen and admin accounts (`role` is `'user'` or `'admin'`). Only `hashed_password` is stored — never plain text. Emails are enforced lowercase and unique.
2. **`road_reports`**: Stores each complaint, original/annotated image URLs (Cloudinary or local fallback), nullable GPS coordinates (`latitude`/`longitude` must either both exist or both be `NULL` so we never invent coordinates), AI summary, and complaint status workflow.
3. **`damage_detections`**: Stores every individual detected defect (bounding box, class, `confidence_score`). Importantly, `severity` and `severity_method` are stored separately from `confidence_score` because model confidence is NOT physical damage severity.
4. **`maintenance_records`**: Tracks inspections, patching, resurfacing, schedules, estimated vs. actual costs, and completion notes/photos.
5. **`admin_logs`**: Records an audit log whenever an admin verifies a complaint, changes status, updates users, or creates repairs. Never put passwords or JWT tokens in `details`.

---

## Step 1: Install PostgreSQL + pgAdmin 4 on Windows

Option A – **Official Graphical Installer (Recommended for beginners)**
1. Download the Windows installer (PostgreSQL 16 or 17) from:
   https://www.enterprisedb.com/downloads/postgres-postgresql-downloads
2. Run the installer and keep these defaults:
   - Components: **PostgreSQL Server**, **pgAdmin 4**, **Command Line Tools**
   - Port: `5432`
   - Superuser (`postgres`): choose a strong password and **remember it** (do not share it in chat!)
3. Finish installation and open **pgAdmin 4** from the Start Menu.

Option B – **PowerShell via `winget`** (run in your own terminal)
```powershell
winget install --id PostgreSQL.PostgreSQL.17 -e
```

---

## Step 2: Create the `roadcare_db` Database

### Using pgAdmin 4 (GUI)
1. Open **pgAdmin 4** and enter the master password you set during install.
2. In the left sidebar, expand **Servers → PostgreSQL 17 → Databases**.
3. Right-click **Databases → Create → Database...**
4. Set **Database** name to: `roadcare_db`
5. Click **Save**.

### Or using `psql` (PowerShell)
```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -h localhost -p 5432 -c "CREATE DATABASE roadcare_db;"
```
*(Replace `17` with `16` if you installed PostgreSQL 16.)*

---

## Step 3: Run the SQL Schema Script

### Using pgAdmin 4 (GUI)
1. Click `roadcare_db` in the left sidebar.
2. Open **Tools → Query Tool**.
3. Click the **Open File** icon and select:
   `C:\Users\kisho\OneDrive\Desktop\roadcare\database\schema\001_init_schema.sql`
4. Click **Execute (F5)**.
5. Refresh **Schemas → public → Tables** to confirm all 5 tables appear:
   - `admin_logs`
   - `damage_detections`
   - `maintenance_records`
   - `road_reports`
   - `users`

### Or using `psql` (PowerShell)
```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -h localhost -p 5432 -d roadcare_db -f "C:\Users\kisho\OneDrive\Desktop\roadcare\database\schema\001_init_schema.sql"
```

---

## Step 4: Configure `backend/.env`

Open `backend/.env` in your editor and update ONLY the password placeholder in `DATABASE_URL`:
```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/roadcare_db
```
*(If your password contains special characters like `@`, `#`, `:`, `/`, or `%`, URL-encode them — e.g. `@` becomes `%40`.)*

Never commit `backend/.env` to Git (it is already in `.gitignore`).

---

## Step 5: Verify Connectivity & Tables from Python

From `C:\Users\kisho\OneDrive\Desktop\roadcare\backend`:
```powershell
.\.venv\Scripts\python.exe -m app.db.test_db
```
It will check:
1. Connection to PostgreSQL (`SELECT 1`)
2. Existence of all 5 required tables
3. Column count and foreign-key count for each table
