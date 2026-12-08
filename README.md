# TechnoStore360 — Global Multi-Region Competitive Price Intelligence

A multi-region competitive price intelligence and dynamic pricing engine built with **FastAPI**, **Playwright**, **PostgreSQL**, and **Next.js (Tailwind CSS)**.

## 1. Running Locally

### Backend (FastAPI + Scraper + Pricing Engine)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Optional: install Chromium for live JS-rendered vendor scraping
playwright install chromium

# Start the API server
uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs`.

### Frontend (Next.js Dashboard)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` to view the dashboard.

## 2. Adding a New Region Dynamically
Open `config/regions.yaml` and append a new region block (no Python or React code changes required):
```yaml
  - code: "DE"
    name: "Germany"
    currency: "EUR"
    currency_symbol: "€"
    locale: "de-DE"
    url_slug: "de-de"
    tax_name: "MwSt"
    default_tax_rate: 0.19
    prices_include_tax: true
    proxy_country: "de"
    pricing_rule:
      strategy: "undercut_lowest"
      undercut_pct: 0.03
      min_margin_pct: 0.15
      competitive_band_pct: 0.03
```
Restart or click **Refresh All** in the dashboard—the new region appears in the Region Switcher, FX normalizer, and Cross-Region Matrix automatically.

## 3. Deploying the Scheduled Auto-Updater
1. **GitHub Actions (Zero-Infra):** Push this repo to GitHub and add `DATABASE_URL`, `FX_API_KEY`, and `GEO_PROXY_URL_TEMPLATE` in **Settings → Secrets and variables → Actions**. `.github/workflows/scheduled-scrape.yml` runs every 6 hours automatically.
2. **Database:** Execute `db/schema.sql` in your PostgreSQL / Supabase SQL editor.
3. **Frontend & API:** Deploy `frontend/` to Vercel (set `NEXT_PUBLIC_API_URL`) and `backend/` to Render, Railway, or Fly.io.
