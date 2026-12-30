# 📰 AI Daily News Agent

A student-friendly daily news briefing: free RSS feeds → Gemini AI summaries & categories → a 5-column dashboard. Built to run on **Render Free** and refresh automatically every morning at **6:00 AM IST** via GitHub Actions (Render Free services sleep, so the cron lives outside the app).

## Dashboard
- **⚡ 60-Second Morning Brief** — top 5 stories, 2–3 sentences each (click a card to jump to it)
- **5 columns:** UP News · UK News (Uttarakhand) · National · Sports · International (top 6–10 stories each, last 24h)
- Category filter pills, instant keyword search, 🔖 bookmarks / saved-only view (localStorage), dark/light mode, “Last Updated” in IST, protected **Refresh Now**

Every story shows: headline, *What Happened* (2 sentences), *Why It Matters* (1 line), category badge, source, time (IST), read time, and the original link.

## Stack
Python · FastAPI · feedparser · Google Gemini (free tier, strict JSON) · Tailwind CSS (CDN) · Postgres via `DATABASE_URL` with an in-memory fallback (no local files — Render’s disk is ephemeral)

## Run locally
```bash
pip install -r requirements.txt
cp .env.example .env   # set GEMINI_API_KEY + CRON_SECRET
uvicorn app.main:app --reload --port 8000
# open http://localhost:8000 → Refresh Now (paste CRON_SECRET)
```
Without `GEMINI_API_KEY` the app still works — it falls back to keyword categories and snippet summaries.

## Deploy on Render (Free)
1. Push this repo to GitHub.
2. **Render → New + → Web Service** → connect the repo. Render detects `render.yaml` (Python, Singapore, free plan, health check `/api/health`).
3. In Render env vars set: `GEMINI_API_KEY` (from https://aistudio.google.com/apikey), `CRON_SECRET` (long random string; `render.yaml` can generate one), and optionally `DATABASE_URL` from a free Supabase/Neon Postgres. Without a database the briefing lives in memory and is regenerated on the next wake — fine for a personal daily briefing, but persistent history needs the DB.
4. Deploy. Free services sleep after ~15 min idle and wake on the first request (the workflow below wakes it before triggering).

## Daily 6 AM IST trigger (GitHub Actions)
`.github/workflows/daily-news.yml` runs at **05:50 IST** (cron `50 5 * * *` with `timezone: Asia/Kolkata`, plus the equivalent UTC `20 0 * * *` fallback), wakes the Render service via `/api/health`, then calls:

```bash
curl -X POST $RENDER_URL/api/trigger-daily-digest -H "X-Cron-Secret: $CRON_SECRET"
```

Add two repo secrets (**Settings → Secrets and variables → Actions**):
- `RENDER_URL` — your service URL, e.g. `https://ai-daily-news-agent.onrender.com`
- `CRON_SECRET` — same value as on Render

Test anytime from the Actions tab → **Run workflow**. Note: GitHub scheduled workflows can be delayed a few minutes and are disabled on inactive forks — check the Actions run if the morning briefing is late.

## API
| Route | Description |
|---|---|
| `GET /` | Dashboard |
| `GET /api/digest` | Latest briefing JSON (columns, highlights, categories) |
| `GET /api/health` | Wake/status check |
| `POST /api/trigger-daily-digest` | Regenerate (needs `X-Cron-Secret` header, `Authorization: Bearer …`, or `?secret=…`) |
