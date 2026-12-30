import asyncio, json, re
import httpx
from .config import ALLOWED_CATEGORIES, GEMINI_API_KEY, GEMINI_MODEL, MIN_STORIES_PER_COLUMN, MAX_STORIES_PER_COLUMN

RULES = [
 ("Court Case", r"\b(high court|supreme court|bail|verdict|petition|plea|judge|tribunal|bench|acquitted|convicted)\b"),
 ("Crime & Legal", r"\b(police|arrest|murder|fir|fraud|scam|theft|robbery|crime|custody|investigation|cbi)\b"),
 ("Education", r"\b(exam|university|college|school|student|neet|jee|upsc|ssc|board exam|scholarship|admission|ugc|iit|nit)\b"),
 ("Finance", r"\b(rbi|bank|gdp|inflation|stock|sensex|nifty|rupee|tax|gst|budget|economy|investment|ipo)\b"),
 ("Tech & Science", r"\b(ai|artificial intelligence|isro|nasa|space|software|cyber|quantum|scientist|semiconductor)\b"),
 ("Health", r"\b(health|hospital|doctor|disease|virus|vaccine|medical|aiims|nutrition)\b"),
 ("Sports", r"\b(cricket|ipl|t20|odi|bcci|football|fifa|olympic|badminton|chess|hockey|tennis|medal|tournament)\b"),
 ("Politics", r"\b(minister|parliament|assembly|election|bjp|congress|party|bill|cabinet|government|policy)\b"),
 ("International", r"\b(united nations|usa|china|russia|ukraine|europe|middle east|gaza|israel|summit|foreign|diplomat)\b"),
]

def infer_category(column_id, title, snippet=""):
    if column_id == "sports":
        return "Sports"
    text = f"{title} {snippet}".lower()
    for cat, pat in RULES:
        if re.search(pat, text):
            return cat
    return "International" if column_id == "international" else "General"

def read_minutes(text):
    words = len((text or "").split())
    return max(1, round(words / 180)) if words else 2

def fallback_stories(column, candidates):
    out = []
    for item in candidates[:8]:
        snippet = item.get("snippet") or ""
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", snippet) if s.strip()]
        summary = " ".join(sentences[:2]) if len(sentences) >= 2 else (sentences[0] if sentences else f"{item['title']}.")
        if len(sentences) < 2:
            summary = f"{summary} This matters for current-affairs awareness in {column.subtitle}.".strip()
        out.append({
            "headline": item["title"], "summary": summary,
            "whyItMatters": f"Useful for exams and daily awareness ({column.subtitle}).",
            "category": infer_category(column.id, item["title"], snippet),
            "source": item["source"], "publishedAt": item["publishedAt"],
            "publishedTimeIST": item["publishedTimeIST"], "link": item["link"],
            "readMinutes": read_minutes(f"{summary} {snippet}"),
        })
    return out

def build_prompt(column, candidates):
    numbered = [{"index": i, "title": c["title"], "source": c["source"],
                 "publishedTimeIST": c["publishedTimeIST"], "snippet": c["snippet"]} for i, c in enumerate(candidates)]
    return "\n".join([
        "You are an expert Indian news editor curating a crisp morning briefing for a university student.",
        f"Section: {column.title} ({column.subtitle}).",
        "Task:",
        "1. Deduplicate stories covering the same event.",
        f"2. Select the top {MIN_STORIES_PER_COLUMN}-{MAX_STORIES_PER_COLUMN} most important stories "
        f"(fewer if fewer unique stories exist). Reference each by its exact candidate \"index\".",
        "3. For each: clean \"headline\" (no source suffix), crisp 2-sentence student-friendly "
        "\"summary\" (what happened), 1-line \"whyItMatters\" (exam/GK/daily-life relevance), "
        f"and exactly one \"category\" from: {', '.join(ALLOWED_CATEGORIES)}.",
        "Candidates JSON:",
        json.dumps(numbered),
    ])

def build_highlights_prompt(top_stories):
    slim = [{"headline": s["headline"], "summary": s.get("summary",""), "category": s.get("category","General"),
             "column": s.get("columnTitle","")} for s in top_stories]
    return "\n".join([
        "Pick the 5 biggest, most exam-relevant stories from this list for a 60-second morning brief.",
        "Return JSON: {\"highlights\": [{\"headline\": \"...\", \"brief\": \"2-3 sentences\", \"category\": \"...\"}]}",
        f"Category must be one of: {', '.join(ALLOWED_CATEGORIES)}.",
        "Stories:", json.dumps(slim),
    ])

async def gemini_json(prompt, schema):
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json", "responseSchema": schema},
    }
    headers = {"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(endpoint, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)

STORY_SCHEMA = {
    "type": "OBJECT",
    "properties": {"stories": {"type": "ARRAY", "items": {
        "type": "OBJECT",
        "properties": {
            "index": {"type": "INTEGER"}, "headline": {"type": "STRING"},
            "summary": {"type": "STRING"}, "whyItMatters": {"type": "STRING"},
            "category": {"type": "STRING", "enum": ALLOWED_CATEGORIES}},
        "required": ["index", "headline", "summary", "whyItMatters", "category"]}}},
    "required": ["stories"],
}

HIGHLIGHT_SCHEMA = {
    "type": "OBJECT",
    "properties": {"highlights": {"type": "ARRAY", "items": {
        "type": "OBJECT",
        "properties": {"headline": {"type": "STRING"}, "brief": {"type": "STRING"},
                       "category": {"type": "STRING", "enum": ALLOWED_CATEGORIES}},
        "required": ["headline", "brief", "category"]}}},
    "required": ["highlights"],
}

async def process_column(column, candidates):
    if not candidates:
        return [], False
    if not GEMINI_API_KEY:
        return fallback_stories(column, candidates), False
    try:
        parsed = await gemini_json(build_prompt(column, candidates), STORY_SCHEMA)
        stories, used = [], set()
        for item in parsed.get("stories", []):
            idx = item.get("index")
            if not isinstance(idx, int) or idx < 0 or idx >= len(candidates) or idx in used:
                continue
            used.add(idx)
            orig = candidates[idx]
            cat = item.get("category") if item.get("category") in ALLOWED_CATEGORIES else infer_category(column.id, item.get("headline") or orig["title"], orig.get("snippet",""))
            stories.append({
                "headline": (item.get("headline") or orig["title"]).strip(),
                "summary": (item.get("summary") or orig.get("snippet") or orig["title"]).strip(),
                "whyItMatters": (item.get("whyItMatters") or "").strip(),
                "category": cat, "source": orig["source"], "publishedAt": orig["publishedAt"],
                "publishedTimeIST": orig["publishedTimeIST"], "link": orig["link"],
                "readMinutes": read_minutes(item.get("summary","")),
                "columnId": column.id, "columnTitle": column.title,
            })
            if len(stories) >= MAX_STORIES_PER_COLUMN:
                break
        if stories:
            return stories, True
        return fallback_stories(column, candidates), False
    except Exception as e:
        print(f"[AI] fallback for {column.id}: {e}")
        return fallback_stories(column, candidates), False

async def build_highlights(all_stories):
    pool = list(all_stories)[:25]
    if not pool:
        return []
    if GEMINI_API_KEY:
        try:
            parsed = await gemini_json(build_highlights_prompt(pool), HIGHLIGHT_SCHEMA)
            out = []
            for h in parsed.get("highlights", [])[:5]:
                if h.get("headline") and h.get("brief"):
                    out.append({"headline": h["headline"].strip(), "brief": h["brief"].strip(),
                                "category": h["category"] if h.get("category") in ALLOWED_CATEGORIES else "General"})
            if out:
                return out
        except Exception as e:
            print(f"[AI] highlights fallback: {e}")
    return [{"headline": s["headline"], "brief": s.get("summary",""), "category": s.get("category","General")} for s in pool[:5]]
