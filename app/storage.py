import asyncio, json
from .config import DATABASE_URL

_memory = None

def _connect():
    import psycopg
    return psycopg.connect(DATABASE_URL, connect_timeout=8)

def _save_db(digest):
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("""CREATE TABLE IF NOT EXISTS daily_digests (
                id BIGSERIAL PRIMARY KEY, generated_at TIMESTAMPTZ NOT NULL, payload JSONB NOT NULL)""")
            cur.execute("INSERT INTO daily_digests (generated_at, payload) VALUES (%s, %s)",
                        (digest["generatedAt"], json.dumps(digest)))
            cur.execute("""DELETE FROM daily_digests WHERE id NOT IN
                (SELECT id FROM daily_digests ORDER BY generated_at DESC LIMIT 14)""")
        conn.commit()

def _load_db():
    with _connect() as conn:
        with conn.cursor() as cur:
            cur.execute("""CREATE TABLE IF NOT EXISTS daily_digests (
                id BIGSERIAL PRIMARY KEY, generated_at TIMESTAMPTZ NOT NULL, payload JSONB NOT NULL)""")
            cur.execute("SELECT payload FROM daily_digests ORDER BY generated_at DESC LIMIT 1")
            row = cur.fetchone()
            conn.commit()
            return row[0] if row else None

async def save_digest(digest):
    global _memory
    _memory = digest
    if not DATABASE_URL:
        return {"persisted": False, "backend": "memory"}
    try:
        await asyncio.to_thread(_save_db, digest)
        return {"persisted": True, "backend": "postgres"}
    except Exception as e:
        print(f"[DB] save failed, memory only: {e}")
        return {"persisted": False, "backend": "memory", "error": str(e)[:200]}

async def load_latest_digest():
    global _memory
    if _memory:
        return _memory, ("postgres+memory" if DATABASE_URL else "memory")
    if not DATABASE_URL:
        return None, "memory"
    try:
        data = await asyncio.to_thread(_load_db)
        if data:
            _memory = data if isinstance(data, dict) else json.loads(data)
        return _memory, "postgres"
    except Exception as e:
        print(f"[DB] load failed: {e}")
        return None, "memory"
