# RFS – Raju Fancy Stores Invoice Management System

Production-ready full-stack invoice management system built for **Raju Fancy Stores (RFS)** (`RETAIL & WHOLESALE GOODS` • `9490049030 | 8885022707`).

## Key Features
- **Exact Approved RFS Invoice Template**: Ivory/cream background, charcoal-black & metallic gold framing, diagonal corner accents, original RFS crown logo & watermark, `Date | To | From` strip, centered table columns, aligned `Freight:` and `Total:` rows, and gold footer ornament.
- **High-Precision ReportLab PDF Export**: A4 Landscape PDFs with selectable text, embedded Unicode TTF fonts supporting the Indian Rupee symbol (`₹`), and automatic multi-page pagination (`1`, `7`, `9`, `20`, `50+` items).
- **Editable OpenPyXL Excel Export**: Branded `.xlsx` files with embedded RFS logo, live formulas (`=C*D`, `=SUM(...)`), and Indian Rupee formatting.
- **Google Drive Cloud Sync**: End-users can connect their Google Drive via OAuth 2.0 to automatically back up generated invoice PDFs into an `RFS Invoices` Drive folder and view/download them directly from the website anytime.
- **Product Catalogue & Historical Snapshots**: Save products with default selling prices; override prices per invoice without altering historical invoices.
- **PostgreSQL Persistence + Alembic Migrations**: Built with SQLAlchemy 2.0, `Decimal`/`NUMERIC` monetary precision, and full JSON backup export.
- **Secure Admin Authentication**: `bcrypt` password hashing + JWT Bearer authentication.

---

## Project Structure

```text
RFS bill generator/
├── assets/                   # Reference template, original logo, extracted transparent logo & watermark
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routers (auth, dashboard, products, invoices, drive)
│   │   ├── assets/           # Bundled logo, watermark, and Noto/Playfair TTF fonts
│   │   ├── core/             # Config, constants, bcrypt/JWT/Fernet security
│   │   ├── database/         # SQLAlchemy engine, session, seed helper
│   │   ├── models/           # ORM models (User, Product, Invoice, InvoiceItem)
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Decimal calculator, PDF, Excel, Google Drive sync
│   │   └── utils/            # Indian currency & date formatting
│   ├── migrations/           # Alembic migrations
│   ├── tests/                # Pytest calculation, PDF/Excel, and E2E API tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Live InvoicePreview, ConfirmModal
│   │   ├── hooks/            # Auth context hook
│   │   ├── layouts/          # Responsive RFS sidebar layout
│   │   ├── pages/            # Login, Dashboard, InvoiceEditor, InvoiceHistory, Products, DriveStorage
│   │   ├── services/         # Axios API client
│   │   └── utils/            # INR formatting & blob downloads
│   ├── vercel.json           # Vercel SPA routing config
│   └── package.json
├── render.yaml               # Render Blueprint (Backend Web Service + Static Site)
└── README.md
```

---

## Local Development Setup

### 1. Backend (FastAPI)
```powershell
cd backend
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit backend/.env and set SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD, and DATABASE_URL
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 2. Frontend (React + Vite)
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```
Open `http://localhost:5173` and sign in using the `ADMIN_USERNAME` and `ADMIN_PASSWORD` you configured in `backend/.env`.

### 3. Run Automated Tests
```powershell
cd backend
python -m pytest -v
```
And verify the frontend production build:
```powershell
cd frontend
npm run build
```

---

## Step-by-Step Free Deployment Guide

### Step 1: Push Repository to GitHub
1. Create a new repository on GitHub named `RFS-Bill-Generator`.
2. From the project root:
   ```powershell
   git add .
   git commit -m "Initial RFS Bill Generator full-stack release"
   git remote add origin https://github.com/<your-username>/RFS-Bill-Generator.git
   git push -u origin main
   ```

### Step 2: Create Free Persistent PostgreSQL Database on Neon DB
1. Sign in to [Neon](https://neon.tech) and create a new project (e.g. `rfs-invoices`).
2. Copy the **Connection String** (`postgresql://user:password@ep-...neon.tech/neondb?sslmode=require`).
3. Keep this ready as `DATABASE_URL`.

### Step 3: (Optional) Configure Google Drive OAuth 2.0
1. Open [Google Cloud Console](https://console.cloud.google.com/) and create/select a project.
2. Enable the **Google Drive API**.
3. Configure the **OAuth Consent Screen** (External or Testing; add your shop owner Gmail as a Test User if not published).
4. Create **OAuth 2.0 Client ID** (Application type: **Web application**).
5. Add Authorized Redirect URI:
   `https://<your-render-backend-service>.onrender.com/api/drive/callback`
6. Copy `Client ID` and `Client Secret` for `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.

### Step 4: Deploy Backend on Render (Free Python Web Service)
1. In [Render](https://render.com), click **New + -> Web Service** and connect your GitHub repo `RFS-Bill-Generator`.
2. Configure:
   - **Root Directory**: `backend`
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/health`
   - **Instance Type**: `Free`
3. Add Environment Variables:
   - `DATABASE_URL`: Your Neon PostgreSQL connection string (`?sslmode=require`)
   - `SECRET_KEY`: Long random 32+ character string
   - `ADMIN_USERNAME`: Your chosen admin username
   - `ADMIN_PASSWORD`: Your chosen strong admin password
   - `FRONTEND_URL`: `https://<your-frontend>.vercel.app` (update after Step 5)
   - `BACKEND_URL`: `https://<your-render-backend>.onrender.com`
   - `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`: From Step 3

### Step 5: Deploy Frontend on Vercel (or Render Static Site)
#### Option A: Vercel (Recommended for Frontend)
1. Import `RFS-Bill-Generator` in [Vercel](https://vercel.com).
2. Set **Root Directory** to `frontend` (Framework Preset: `Vite`, Build Command: `npm run build`, Output Directory: `dist`). `frontend/vercel.json` handles React Router SPA rewrites automatically.
3. Add Environment Variable:
   - `VITE_API_URL=https://<your-render-backend>.onrender.com`
4. Deploy, then copy your `https://<your-app>.vercel.app` URL back into Render's `FRONTEND_URL` environment variable.

#### Option B: Render Static Site
Use the included root `render.yaml` Blueprint or create a Static Site with `rootDir: frontend`, build `npm install && npm run build`, publish `dist`, and rewrite `/* -> /index.html`.

---

## Free-Tier Hosting Reality & Always-On Considerations

While the stack above can run at **$0/month**, free tiers have real platform limits you should plan around:
- **Render Free Web Service**: Includes **750 free instance hours/month** across your workspace, but **automatically spins down after 15 minutes of inactivity**. The next request triggers a **~30–60 second cold start**. Render Free does **not** guarantee permanent, uninterrupted 24/7 uptime.
- **Neon DB Free Tier**: Includes **100 CU-hours/month** per project and **auto-suspends compute after 5 minutes of inactivity** (cannot be disabled on the Free tier). Waking from suspend takes ~1–2 seconds. If 100 CU-hours are exhausted in a month, Neon pauses compute until the next billing reset (no accidental charges; data remains safe).
- **Important Note on `/health`**: The `/health` endpoint intentionally does **not** run database queries so health checks do not consume Neon DB CU-hours. This codebase does **not** include fake keep-alive loops.
- **Paid Always-On Upgrade Path (when your business needs instant 24/7 response)**:
  - Render Starter Web Service (~$7/month): Eliminates 15-minute spin-down and cold starts.
  - Neon Launch (usage-based): Allows disabling auto-suspend or increasing compute limits.
  - Because the app uses standard FastAPI, React, and PostgreSQL (`DATABASE_URL`), it is 100% portable to any VPS, Railway, Fly.io, or AWS/GCP host at any time.
