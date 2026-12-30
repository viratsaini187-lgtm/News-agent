import asyncio, html, re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import feedparser
from .config import LOOKBACK_HOURS, MAX_CANDIDATES_PER_COLUMN

def strip_html(text):
    text = html.unescape(str(text or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def format_ist(dt):
    if isinstance(dt, str):
        return dt
    try:
        from zoneinfo import ZoneInfo
        return dt.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %I:%M %p IST")
    except Exception:
        return dt.astimezone(timezone.utc).strftime("%d %b %Y, %I:%M %p UTC")

def parse_date(entry):
    dt = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if dt:
        try:
            return datetime(*dt[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    raw = getattr(entry, "published", None) or getattr(entry, "updated", None)
    if raw:
        try:
            d = parsedate_to_datetime(raw)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return None

def title_key(title):
    return re.sub(r"[^a-z0-9\s]", "", title.lower()).strip()[:90]

STOP = set("the a an of in on to for and or at by with from as is are was were be been will after over amid says say new india".split())
def tokens(title):
    return set(w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in STOP and len(w) > 2)

def similar(a_tokens, seen_token_sets):
    for s in seen_token_sets:
        if not a_tokens or not s:
            continue
        inter = len(a_tokens & s)
        union = len(a_tokens | s)
        if union and inter / union >= 0.72:
            return True
    return False

def parse_feed(feed):
    try:
        parsed = feedparser.parse(feed.url)
        return feed, list(getattr(parsed, "entries", []) or [])
    except Exception as e:
        print(f"[RSS] {feed.name} failed: {e}")
        return feed, []

def split_title_source(raw, feed_name):
    clean = strip_html(raw)
    if feed_name.startswith("Google News"):
        idx = clean.rfind(" - ")
        if idx > 10:
            return clean[:idx].strip(), clean[idx+3:].strip() or feed_name
    return clean, feed_name

async def fetch_column_candidates(column, now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=LOOKBACK_HOURS)
    results = await asyncio.gather(*[asyncio.to_thread(parse_feed, f) for f in column.feeds])
    candidates, seen_urls, seen_keys, seen_tok = [], set(), set(), []
    for feed, items in results:
        for item in items:
            link = strip_html(getattr(item, "link", "") or "")
            if not link or link in seen_urls:
                continue
            published = parse_date(item)
            if not published or published < cutoff:
                continue
            title, source = split_title_source(getattr(item, "title", ""), feed.name)
            if not title:
                continue
            key = title_key(title)
            tok = tokens(title)
            if key in seen_keys or similar(tok, seen_tok):
                continue
            seen_urls.add(link); seen_keys.add(key); seen_tok.append(tok)
            snippet = strip_html(getattr(item, "summary", "") or getattr(item, "description", "") or "")[:340]
            candidates.append({
                "title": title, "snippet": snippet, "source": source, "link": link,
                "publishedAt": published.isoformat(), "publishedTimeIST": format_ist(published),
            })
    candidates.sort(key=lambda c: c["publishedAt"], reverse=True)
    return candidates[:MAX_CANDIDATES_PER_COLUMN]
