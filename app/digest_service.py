import asyncio
from datetime import datetime, timezone
from .config import COLUMNS, GEMINI_API_KEY
from .rss_fetcher import fetch_column_candidates, format_ist
from .ai_processor import process_column, build_highlights
from .storage import save_digest

_lock = asyncio.Lock()

async def build_digest():
    now = datetime.now(timezone.utc)
    candidate_lists = await asyncio.gather(*[fetch_column_candidates(c, now) for c in COLUMNS])
    columns, all_stories = [], []
    for start in range(0, len(COLUMNS), 2):  # batches of 2 respect free-tier Gemini RPM
        batch = COLUMNS[start:start+2]
        results = await asyncio.gather(*[
            process_column(col, candidate_lists[start+i]) for i, col in enumerate(batch)])
        for col, (stories, ai_used) in zip(batch, results):
            for s in stories:
                s.setdefault("columnId", col.id); s.setdefault("columnTitle", col.title)
            columns.append({"id": col.id, "title": col.title, "subtitle": col.subtitle,
                            "storyCount": len(stories), "aiUsed": ai_used, "stories": stories})
            all_stories.extend(stories)
    highlights = await build_highlights(all_stories)
    digest = {
        "generatedAt": now.isoformat(), "lastUpdatedIST": format_ist(now),
        "aiConfigured": bool(GEMINI_API_KEY),
        "aiColumnsCount": sum(1 for c in columns if c["aiUsed"]),
        "totalStories": sum(c["storyCount"] for c in columns),
        "highlights": highlights, "columns": columns,
    }
    storage_result = await save_digest(digest)
    return digest, storage_result

async def trigger_daily_digest():
    async with _lock:
        return await build_digest()
