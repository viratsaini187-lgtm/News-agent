import asyncio, hmac
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from .config import PORT, ALLOWED_CATEGORIES, COLUMNS, CRON_SECRET, DATABASE_URL, GEMINI_API_KEY
from .storage import load_latest_digest
from .digest_service import trigger_daily_digest

STALE_SECONDS = 60 * 60  # auto-refresh at most once per hour (live for ~1 hour)
_refresh_task = None

async def _run_refresh():
    try:
        await trigger_daily_digest()
    except Exception as e:
        print(f'[AutoRefresh] failed: {e}')

def maybe_schedule_refresh(data):
    global _refresh_task
    if _refresh_task is not None and not _refresh_task.done():
        return
    stale = True
    if data and data.get('generatedAt'):
        try:
            gen = datetime.fromisoformat(str(data['generatedAt']).replace('Z', '+00:00'))
            stale = (datetime.now(timezone.utc) - gen).total_seconds() > STALE_SECONDS
        except Exception:
            stale = True
    if stale:
        _refresh_task = asyncio.create_task(_run_refresh())

BASE = Path(__file__).resolve().parent.parent
PUBLIC = BASE / "public"

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

app = FastAPI(title="AI Daily News Agent", lifespan=lifespan)

def empty_digest(backend):
    return {"empty": True, "storageBackend": backend, "aiConfigured": bool(GEMINI_API_KEY),
            "lastUpdatedIST": None, "totalStories": 0, "highlights": [],
            "categories": ALLOWED_CATEGORIES,
            "columns": [{"id": c.id, "title": c.title, "subtitle": c.subtitle,
                         "storyCount": 0, "aiUsed": False, "stories": []} for c in COLUMNS]}

@app.get("/api/health")
async def health():
    digest, backend = await load_latest_digest()
    return {"ok": True, "status": "awake", "storageBackend": backend,
            "dbConfigured": bool(DATABASE_URL), "aiConfigured": bool(GEMINI_API_KEY),
            "hasDigest": bool(digest), "lastUpdatedIST": digest.get("lastUpdatedIST") if digest else None}

@app.get("/api/digest")
async def digest():
    data, backend = await load_latest_digest()
    maybe_schedule_refresh(data)  # live mode: self-refresh in background when stale
    if not data:
        return {**empty_digest(backend), 'refreshing': True}
    return {"empty": False, "storageBackend": backend, "categories": ALLOWED_CATEGORIES, 'refreshing': bool(_refresh_task and not _refresh_task.done()), **data}

def provided_secret(request: Request, x_cron_secret: str | None, authorization: str | None):
    if x_cron_secret:
        return x_cron_secret
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    s = request.query_params.get("secret")
    return s or ""

@app.post("/api/trigger-daily-digest")
async def trigger(request: Request, x_cron_secret: str | None = Header(default=None),
                  authorization: str | None = Header(default=None)):
    if not CRON_SECRET:
        return JSONResponse(status_code=503, content={"ok": False, "error": "CRON_SECRET is not configured on the server."})
    provided = provided_secret(request, x_cron_secret, authorization)
    if not hmac.compare_digest(provided, CRON_SECRET):
        return JSONResponse(status_code=401, content={"ok": False, "error": "Invalid or missing CRON_SECRET."})
    try:
        data, storage_result = await trigger_daily_digest()
        return {"ok": True, "lastUpdatedIST": data["lastUpdatedIST"], "totalStories": data["totalStories"],
                "aiColumnsCount": data["aiColumnsCount"], "storage": storage_result}
    except Exception as e:
        print(f"[API] digest failed: {e}")
        return JSONResponse(status_code=500, content={"ok": False, "error": "Failed to generate daily digest."})

@app.get("/")
async def index():
    return FileResponse(PUBLIC / "index.html")

if PUBLIC.exists():
    app.mount("/static", StaticFiles(directory=str(PUBLIC)), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=PORT)
