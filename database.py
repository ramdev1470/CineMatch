"""
database.py — SQLite setup + TMDB fetch pipeline

Flow:
  1. First run → DB empty → fetch 500 movies + 500 TV shows
  2. Every Saturday midnight → fetch new releases (no duplicates)
  3. User exhausts content → fetch next batch on demand
"""

import sqlite3
import httpx
import asyncio
import os
import re
import json
from datetime import datetime

TMDB_API_KEY  = os.getenv("TMDB_API_KEY", "7558a8491c52de18243929b8e827d3f3")
TMDB_BASE     = "https://api.themoviedb.org/3"
DB_PATH       = os.getenv("DB_PATH", "data/cinematch.db")
INITIAL_PAGES = 25    # ~500 titles per content type
REFRESH_PAGES = 10    # ~200 new titles per weekend refresh
BATCH_SIZE    = 5     # concurrent requests

MOVIE_GENRES = {
    28:"Action", 12:"Adventure", 16:"Animation", 35:"Comedy", 80:"Crime",
    99:"Documentary", 18:"Drama", 10751:"Family", 14:"Fantasy", 36:"History",
    27:"Horror", 10402:"Musical", 9648:"Mystery", 10749:"Romance",
    878:"Science Fiction", 53:"Thriller", 10752:"War", 37:"Western"
}
TV_GENRES = {
    10759:"Action", 16:"Animation", 35:"Comedy", 80:"Crime", 99:"Documentary",
    18:"Drama", 10751:"Family", 10762:"Kids", 9648:"Mystery",
    10765:"Science Fiction", 10768:"War", 37:"Western", 14:"Fantasy",
    27:"Horror", 10749:"Romance", 10766:"Soap", 10764:"Reality"
}

MOVIE_ENDPOINTS = ["/movie/popular", "/movie/top_rated", "/movie/now_playing", "/movie/upcoming"]
TV_ENDPOINTS    = ["/tv/popular",    "/tv/top_rated",    "/tv/on_the_air",    "/tv/airing_today"]


# ── DB setup ──────────────────────────────────────────────────────────────
def get_db():
    os.makedirs(os.path.dirname(DB_PATH) if os.path.dirname(DB_PATH) else ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS titles (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            tmdb_id      INTEGER UNIQUE,
            content_type TEXT    NOT NULL,
            title        TEXT    NOT NULL,
            description  TEXT,
            genre        TEXT,
            genre_list   TEXT,
            rating       REAL,
            release_date TEXT,
            language     TEXT,
            poster_path  TEXT,
            popularity   REAL,
            combined     TEXT,
            created_at   TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            val TEXT
        );
    """)
    conn.commit()
    conn.close()
    print("DB initialised.")


def get_stats():
    conn = get_db()
    m = conn.execute("SELECT COUNT(*) FROM titles WHERE content_type='movie'").fetchone()[0]
    t = conn.execute("SELECT COUNT(*) FROM titles WHERE content_type='tv'").fetchone()[0]
    conn.close()
    return {"movies": m, "tv": t}


def set_meta(k, v):
    conn = get_db()
    conn.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, str(v)))
    conn.commit(); conn.close()


def get_meta(k):
    conn = get_db()
    row = conn.execute("SELECT val FROM meta WHERE key=?", (k,)).fetchone()
    conn.close()
    return row[0] if row else None


# ── TMDB helpers ──────────────────────────────────────────────────────────
def _clean(text):
    text = str(text).lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def _genres(ids, is_tv):
    gmap   = TV_GENRES if is_tv else MOVIE_GENRES
    genres = list(dict.fromkeys(gmap[g] for g in ids if g in gmap))
    return ", ".join(genres[:3]), genres


def _upsert(conn, row):
    conn.execute("""
        INSERT INTO titles
            (tmdb_id, content_type, title, description, genre, genre_list,
             rating, release_date, language, poster_path, popularity, combined)
        VALUES
            (:tmdb_id, :content_type, :title, :description, :genre, :genre_list,
             :rating, :release_date, :language, :poster_path, :popularity, :combined)
        ON CONFLICT(tmdb_id) DO UPDATE SET
            title=excluded.title, description=excluded.description,
            genre=excluded.genre, genre_list=excluded.genre_list,
            rating=excluded.rating, release_date=excluded.release_date,
            language=excluded.language, poster_path=excluded.poster_path,
            popularity=excluded.popularity, combined=excluded.combined
    """, row)


async def _fetch_page(client, endpoint, page):
    url = f"{TMDB_BASE}{endpoint}?api_key={TMDB_API_KEY}&page={page}&language=en-US"
    for attempt in range(3):
        try:
            res = await client.get(url, timeout=10.0)
            if res.status_code == 429:
                await asyncio.sleep(2 ** attempt)
                continue
            return res.json()
        except Exception:
            await asyncio.sleep(1)
    return {}


async def _fetch_and_store(content_type: str, pages: int) -> int:
    """Fetch from all TMDB endpoints and store in SQLite. Returns added count."""
    is_tv     = content_type == "tv"
    endpoints = TV_ENDPOINTS if is_tv else MOVIE_ENDPOINTS
    conn      = get_db()
    added     = 0
    seen_ids  = set()

    async with httpx.AsyncClient() as client:
        for endpoint in endpoints:
            for start in range(1, pages + 1, BATCH_SIZE):
                end   = min(start + BATCH_SIZE, pages + 1)
                tasks = [_fetch_page(client, endpoint, p) for p in range(start, end)]
                pages_data = await asyncio.gather(*tasks)

                for data in pages_data:
                    for item in data.get("results", []):
                        tmdb_id = item.get("id")
                        if not tmdb_id or tmdb_id in seen_ids:
                            continue
                        seen_ids.add(tmdb_id)

                        title = item.get("title") or item.get("name", "")
                        desc  = item.get("overview", "")
                        if not title or not desc or len(desc) < 20:
                            continue

                        genre_str, genre_list = _genres(item.get("genre_ids", []), is_tv)
                        if not genre_str:
                            genre_str, genre_list = "Drama", ["Drama"]

                        _upsert(conn, {
                            "tmdb_id":      tmdb_id,
                            "content_type": content_type,
                            "title":        title.strip().title(),
                            "description":  desc.strip(),
                            "genre":        genre_str,
                            "genre_list":   json.dumps([g.lower() for g in genre_list]),
                            "rating":       item.get("vote_average"),
                            "release_date": item.get("release_date") or item.get("first_air_date"),
                            "language":     (item.get("original_language") or "").upper(),
                            "poster_path":  item.get("poster_path"),
                            "popularity":   item.get("popularity", 0),
                            # combined = title + genre×2 + description
                            # genre repeated for stronger TF-IDF signal
                            "combined":     _clean(
                                title + " " + (genre_str + " ") * 2 + desc
                            ),
                        })
                        added += 1

                conn.commit()
                await asyncio.sleep(0.25)   # be polite to TMDB

    conn.close()
    set_meta(f"last_refresh_{content_type}", datetime.now().isoformat())
    pages_done = int(get_meta(f"pages_done_{content_type}") or 0) + pages
    set_meta(f"pages_done_{content_type}", pages_done)
    print(f"TMDB [{content_type}]: {added} titles stored/updated.")
    return added


async def _fetch_by_language(content_type: str, lang_code: str, pages: int = 10) -> int:
    """Fetch titles for a specific language using TMDB discover endpoint."""
    is_tv      = content_type == "tv"
    media_type = "tv" if is_tv else "movie"
    conn       = get_db()
    added      = 0
    seen_ids   = set()

    async with httpx.AsyncClient() as client:
        for page in range(1, pages + 1):
            url = (
                f"{TMDB_BASE}/discover/{media_type}"
                f"?api_key={TMDB_API_KEY}"
                f"&with_original_language={lang_code.lower()}"
                f"&sort_by=popularity.desc"
                f"&page={page}&language=en-US"
            )
            data = {}
            for attempt in range(3):
                try:
                    res = await client.get(url, timeout=10.0)
                    if res.status_code == 429:
                        await asyncio.sleep(2 ** attempt); continue
                    data = res.json(); break
                except Exception:
                    await asyncio.sleep(1)

            for item in data.get("results", []):
                tmdb_id = item.get("id")
                if not tmdb_id or tmdb_id in seen_ids: continue
                seen_ids.add(tmdb_id)

                title = item.get("title") or item.get("name", "")
                desc  = item.get("overview", "")
                if not title or not desc or len(desc) < 20: continue

                genre_str, genre_list = _genres(item.get("genre_ids", []), is_tv)
                if not genre_str: genre_str, genre_list = "Drama", ["Drama"]

                _upsert(conn, {
                    "tmdb_id":      tmdb_id,
                    "content_type": content_type,
                    "title":        title.strip().title(),
                    "description":  desc.strip(),
                    "genre":        genre_str,
                    "genre_list":   json.dumps([g.lower() for g in genre_list]),
                    "rating":       item.get("vote_average"),
                    "release_date": item.get("release_date") or item.get("first_air_date"),
                    "language":     lang_code.upper(),
                    "poster_path":  item.get("poster_path"),
                    "popularity":   item.get("popularity", 0),
                    "combined":     _clean(title + " " + (genre_str + " ") * 2 + desc),
                })
                added += 1

            conn.commit()
            await asyncio.sleep(0.25)

    conn.close()
    print(f"Language fetch [{lang_code}] {content_type}: {added} titles.")
    return added


# ── Public API ────────────────────────────────────────────────────────────
def initial_fetch():
    """Sync wrapper — called once at first startup when DB is empty."""
    print("First run — fetching from TMDB (~500 movies + 500 TV shows)…")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    m = loop.run_until_complete(_fetch_and_store("movie", INITIAL_PAGES))
    t = loop.run_until_complete(_fetch_and_store("tv",    INITIAL_PAGES))
    loop.close()
    print(f"Initial fetch done: {m} movies, {t} TV shows.")


async def weekend_refresh() -> dict:
    """Called every Saturday midnight — fetch new releases."""
    print(f"[{datetime.now()}] Weekend refresh starting…")
    m = await _fetch_and_store("movie", REFRESH_PAGES)
    t = await _fetch_and_store("tv",    REFRESH_PAGES)
    print(f"[{datetime.now()}] Weekend refresh done: {m} movies, {t} TV.")
    return {"movies": m, "tv": t}


async def fetch_more(content_type: str, extra_pages: int = 10) -> int:
    """Called when user has seen all available content."""
    already = int(get_meta(f"pages_done_{content_type}") or INITIAL_PAGES)
    print(f"Fetching more {content_type} (pages {already+1}–{already+extra_pages})…")
    return await _fetch_and_store(content_type, extra_pages)


async def fetch_by_language(content_type: str, lang_code: str) -> int:
    """Called when user picks a language with few results."""
    return await _fetch_by_language(content_type, lang_code, pages=10)
