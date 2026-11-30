# SLBM INTELLIGENCE
### *Smart Securities Lending. Intelligent Portfolio Opportunities.*

An institutional-grade fintech platform designed for asset managers, hedge funds, family offices, and custodians to manage multiple client portfolios, monitor NSE Securities Lending and Borrowing Mechanism (SLBM) opportunities, analyze liquidity depth, detect underlying stock price movements, and dispatch real-time surveillance alerts.

---

## 🏛️ System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        SLBM INTELLIGENCE TERMINAL                      │
│                  Next.js App Router • Tailwind CSS • Recharts          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / JSON API
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        FASTAPI BACKEND SERVICE                         │
│       Async Worker • Alert Engine • Opportunity Matcher • Liquidity    │
└──────────────┬────────────────────┬────────────────────┬───────────────┘
               │                    │                    │
               ▼                    ▼                    ▼
     ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
     │  PostgreSQL /    │  │   Official NSE   │  │   Telegram Bot   │
     │  Supabase (RLS)  │  │   SLBM Reports   │  │   Surveillance   │
     └──────────────────┘  └──────────────────┘  └──────────────────┘
```

---

## ⚡ Core Features

### 1. Institutional Design System
- **Dark Terminal Theme**: Navy `#070B14`, `#0D1322`, Charcoal panels with subtle violet `#6366F1` and cyan `#38BDF8` accents.
- **Color Semantics**: Emerald green (`#10B981`) for lending opportunities, ruby red (`#EF4444`) for negative price movements, amber (`#F59E0B`) for warnings.
- **Monospace Financial Numerics**: Custom currency formatters (`₹`), percentages, and high-density tables.

### 2. Multi-Client Portfolio Management & Strict Isolation
- **Segregated Portfolios**: Every institutional client has an isolated Demat account and approved lending limit. Holdings are strictly isolated and never cross-polluted.
- **Free vs. Total Holdings**: Explicit separation between **Total Shares Held** and **Free Lendable Quantity**.
- **Credit Limits & Custodian Mandates**: Configurable haircut buffers (default 10%) and custodian profiles (HDFC, ICICI, Orbis, etc.).

### 3. Excel / CSV Batch Portfolio Import
- **Multi-Client File Support**: Upload single spreadsheets containing holdings across multiple institutional clients.
- **Automatic Column Detection**: Smart alias detection for `Client ID`, `Symbol`, `ISIN`, `Quantity`, `Available Quantity`, `Average Price`.
- **Pre-flight Validation & Previews**: Identifies missing symbols, zero quantities, capped available shares, and duplicates before committing.
- **Historical Comparison (Diffs)**: Automatically computes delta quantities between previous and newly imported positions.
- **Downloadable Template**: Pre-formatted `.xlsx` template with guidelines.

### 4. Underlying Stock Price Alert Engine
- **Formula**:
  $$\text{Change Percentage} = \left(\frac{\text{Current Underlying LTP} - \text{Previous Close}}{\text{Previous Close}}\right) \times 100$$
- **Alert Tiers**:
  - `LEVEL 1`: Absolute movement $\ge 0.50\%$
  - `LEVEL 2`: Absolute movement $\ge 1.00\%$
  - `LEVEL 3`: Absolute movement $\ge 2.00\%$
- **Bidirectional Surveillance**: Monitors both upward spikes ($+$) and downward drops ($-$).
- **Stateful Upgrades & Deduplication**: Prevents alert spam by upgrading alerts only when higher thresholds are breached.
- **Comprehensive Context**: Includes Client Code, Available Shares, Prev Close, Current LTP, SLBM Fee, Best Bid/Offer, Spread %, Yield, Open Positions, and Liquidity Score.

### 5. Dedicated Series B Scanner
- Dedicated surveillance of **Series B reverse-leg contracts** across the next two calendar months dynamically.
- Independent multi-criteria filters for yield, spread tightness, liquidity score, and underlying movement.
- Maps eligible client inventory directly against active bids.

### 6. Explainable Liquidity Analyzer (0–100)
- **8-Factor Scoring Engine**:
  1. Best Bid Quantity Depth (20%)
  2. Best Offer Quantity Depth (15%)
  3. Bid-Offer Spread Tightness (20%)
  4. SLBM Trading Volume (15%)
  5. Open Positions / Open Interest (10%)
  6. Turnover (10%)
  7. Underlying Cash Market Volume (10%)
- **Categories**:
  - `High Liquidity`: 80–100
  - `Medium Liquidity`: 50–79
  - `Low Liquidity`: 0–49

### 7. Client-Wise Opportunity Matching
- Cross-references: $\text{Client Available Inventory} \times \text{NSE SLBM Eligible Securities} \times \text{Contract Series} \times \text{Yield} \times \text{Liquidity}$.
- **Suggested Lending Quantity**: Automatically constrained by:
  $$\text{Suggested Quantity} = \min(\text{Available Shares}, \text{Orderbook Bid Depth}, \text{Client Approved Limit})$$
- Strictly guarantees that suggested lending never exceeds client-available unencumbered shares.

### 8. Lending Income & Yield Calculator
- Gross Lending Income: $\text{Quantity} \times \text{Lending Fee Per Share}$
- Net Return calculation after custody charges (bps), exchange transaction fees (bps), and GST (18%).
- Effective collateral value estimation after haircut buffers.
- Prominent compliance disclaimers on non-guaranteed returns.

### 9. Multi-Channel Alert Center & Telegram Bot
- In-app notification center with real-time badges.
- Built-in Telegram Bot dispatcher transmitting HTML-formatted institutional alerts directly to channels or direct chats.
- One-click Excel export of alert history.

### 10. Reporting Center
- Instant export in both **Excel (.xlsx)** and **PDF** formats:
  1. Client Portfolio Report
  2. Client-wise SLBM Opportunity Report
  3. Series B Opportunity Report
  4. Liquidity Analysis Report
  5. Underlying Price Movement Report
  6. Lending Income Estimate
  7. Monthly Performance Report

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Recharts, Framer Motion, Lucide Icons |
| **Backend** | Python 3.11+, FastAPI, SQLAlchemy 2.0 (Async), aiosqlite / asyncpg, ReportLab, Pandas, OpenPyXL |
| **Database** | PostgreSQL / Supabase, Row Level Security (RLS) policies, Async SQLite local dev fallback |
| **Authentication** | Supabase Auth JWT / Google OAuth 2.0 / Local Secure Bearer JWT |

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.11+
- Node.js v18+ and npm

### 1. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Create virtual environment (if not already created)
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations and seed default institutional portfolios
python -m app.seed

# Start the FastAPI server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
The backend API is now running on `http://127.0.0.1:8000` with interactive Swagger docs at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Build or start development server
npm run dev
```
The frontend is now running on `http://localhost:3000`.

---

## 🔑 Default Credentials

The bootstrap process creates a default Super Admin account:
- **Email**: `admin@slbm.terminal`
- **Password**: `Admin@123`

You can also click **"Continue with Google"** on the login page to initiate Google OAuth.

---

## 🧪 Running Automated Tests

A comprehensive unit test suite is included in `backend/tests/`:
```bash
cd backend
.\venv\Scripts\pytest
```
Tests cover:
- Percentage movement calculation formula
- Alert threshold determinations (Level 1, Level 2, Level 3)
- Explainable liquidity scoring (0 to 100)
- Lending calculator gross/net return math
- Excel column synonym mapping and detection

---

## 📦 Production Deployment

### Database (PostgreSQL / Supabase)
1. Run `backend/migrations/001_initial_schema.sql` in your PostgreSQL database.
2. Run `backend/migrations/002_supabase_rls.sql` to enable Row Level Security policies.
3. Configure `DATABASE_URL` in `backend/.env`.

---

## 🚀 Deploying to Render (Free Tier or Production)

This repository includes a ready-to-deploy **`render.yaml` Blueprint** that provisions:
1. **FastAPI Web Service** (Python 3.11 runtime)
2. **Next.js Web Service** (Node 20 runtime)
3. **Render Managed PostgreSQL Database** (Free tier)

### Option A: 1-Click Render Blueprint (Recommended)
1. Push this repository to your GitHub account (see instructions below).
2. Go to [dashboard.render.com](https://dashboard.render.com/) and click **New +** -> **Blueprint**.
3. Connect your GitHub repository.
4. Render will read `render.yaml` and automatically configure the database, backend service, and frontend service.
5. Click **Apply** to deploy.

### Option B: Manual Service Creation on Render
#### 1. PostgreSQL Database
- Click **New +** -> **PostgreSQL**.
- Name: `slbm-postgres`
- Plan: Free
- Copy the **Internal Database URL**.

#### 2. Backend Service
- Click **New +** -> **Web Service**.
- Connect your GitHub repo.
- Root Directory: `backend`
- Environment: `Python`
- Build Command: `pip install --upgrade pip && pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment Variables:
  - `DATABASE_URL`: (Paste Render PostgreSQL connection string)
  - `PORT`: `10000`
  - `ENV`: `production`
  - `DEBUG`: `false`
  - `JWT_SECRET`: (Random 32-character string)
  - `CORS_ORIGINS`: `["*"]`

#### 3. Frontend Service
- Click **New +** -> **Web Service**.
- Connect your GitHub repo.
- Root Directory: `frontend`
- Environment: `Node`
- Build Command: `npm install && npm run build`
- Start Command: `npm start`
- Environment Variables:
  - `NODE_ENV`: `production`
  - `NEXT_PUBLIC_API_URL`: `https://your-backend-service.onrender.com/api/v1`

---

## 🐙 Pushing to Your GitHub Repository

Run these commands in your project root terminal:

```bash
# 1. Add your GitHub remote (replace USERNAME and REPO_NAME with yours)
git remote add origin https://github.com/USERNAME/REPO_NAME.git

# 2. Push to main branch
git push -u origin main
```

---

## 💼 Manual Portfolio Holdings Management

In addition to bulk Excel imports, administrators can manage holdings manually:
- **Add Stock**: Go to **Holdings** -> Click **"+ Add Stock Manually"** -> Select client, enter symbol (`RELIANCE`, `TCS`, `INFY`), total shares, lendable shares, and average buy price.
- **Edit Shares**: Click the **Pencil** icon on any holding to adjust quantities or lending availability in real-time.
- **Delete Stock**: Click the **Trash** icon to remove a security.
- **Clear Demo Data**: Click **"Clear Demo Data"** to wipe out sample clients and start with a completely empty, production-ready ledger while keeping live NSE market data intact.
- **Automatic Matching**: Every manual addition, update, or deletion automatically triggers the **Opportunity Matcher** and **Price Movement Surveillance Engine**.


### Frontend Deployment (Vercel)
Deploy `frontend/` as a Next.js application on Vercel:
- Set Environment Variable: `NEXT_PUBLIC_API_URL=https://your-api-domain.com/api/v1`

### Backend Deployment (Linux VPS)
Run FastAPI via systemd and Nginx reverse proxy:
```ini
[Unit]
Description=SLBM Intelligence Backend Service
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/slbm/backend
ExecStart=/var/www/slbm/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 📄 License
Institutional Proprietary Financial Software. All rights reserved.
