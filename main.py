"""
CineMatch Backend — FastAPI v4
Run: uvicorn main:app --reload --reload-exclude "data/*"

On first run: auto-fetches 500 movies + 500 TV shows from TMDB
Every Saturday midnight: auto-refreshes new releases
"""

import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import pandas as pd
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database     import init_db, get_stats, initial_fetch, weekend_refresh, fetch_more, fetch_by_language
from preprocessor import load_movies, load_tvshows
from vectorizer   import build_tfidf
from recommender  import recommend
from user_profile import UserProfile

# ── Globals ───────────────────────────────────────────────────────────────
movies_df = tv_df = None
mov_vec = mov_mat = tv_vec = tv_mat = None
sessions: dict[str, UserProfile] = {}
scheduler = AsyncIOScheduler()

TMDB_IMG  = "https://image.tmdb.org/t/p/w300"
ADMIN_KEY = os.getenv("ADMIN_KEY", "cinematch-admin")


def get_user(sid: str) -> UserProfile:
    if sid not in sessions:
        sessions[sid] = UserProfile()
    return sessions[sid]


def load_all():
    """Load both datasets from SQLite and build TF-IDF matrices."""
    global movies_df, tv_df, mov_vec, mov_mat, tv_vec, tv_mat
    movies_df = load_movies()
    tv_df     = load_tvshows()
    if movies_df is not None and not movies_df.empty:
        mov_vec, mov_mat = build_tfidf(movies_df, cache_path="data/tfidf_movies.pkl")
    if tv_df is not None and not tv_df.empty:
        tv_vec, tv_mat   = build_tfidf(tv_df,     cache_path="data/tfidf_tv.pkl")
    m = len(movies_df) if movies_df is not None else 0
    t = len(tv_df)     if tv_df     is not None else 0
    print(f"Data ready: {m} movies, {t} TV shows.")


def get_dataset(ct: str):
    if ct == "tv": return tv_df, tv_vec, tv_mat
    return movies_df, mov_vec, mov_mat


# ── Background reload (no uvicorn restart) ────────────────────────────────
async def _bg_reload_movies():
    global movies_df, mov_vec, mov_mat
    movies_df = load_movies()
    if movies_df is not None and not movies_df.empty:
        mov_vec, mov_mat = build_tfidf(movies_df, "data/tfidf_movies.pkl", force_rebuild=True)
    print("[BG] Movies reloaded.")

async def _bg_reload_tv():
    global tv_df, tv_vec, tv_mat
    tv_df = load_tvshows()
    if tv_df is not None and not tv_df.empty:
        tv_vec, tv_mat = build_tfidf(tv_df, "data/tfidf_tv.pkl", force_rebuild=True)
    print("[BG] TV shows reloaded.")

async def _bg_fetch_more(ct: str):
    await fetch_more(ct, extra_pages=10)
    if ct == "movie": await _bg_reload_movies()
    else:             await _bg_reload_tv()

async def _bg_fetch_language(ct: str, lang: str):
    added = await fetch_by_language(ct, lang)
    if added > 0:
        if ct == "movie": await _bg_reload_movies()
        else:             await _bg_reload_tv()

async def _scheduled_refresh():
    """Runs every Saturday midnight."""
    print("=== Saturday midnight auto-refresh ===")
    await weekend_refresh()
    await _bg_reload_movies()
    await _bg_reload_tv()
    print("=== Auto-refresh complete ===")


# ── App lifespan ──────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("CineMatch starting…")
    init_db()

    stats = get_stats()
    print(f"DB: {stats['movies']} movies, {stats['tv']} TV shows")

    # First run — DB empty → fetch from TMDB
    if stats["movies"] < 50 or stats["tv"] < 50:
        print("DB empty — fetching from TMDB (~500 + 500 titles, takes ~2 min)…")
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, initial_fetch)

    load_all()

    # Schedule Saturday midnight auto-refresh
    scheduler.add_job(
        _scheduled_refresh,
        CronTrigger(day_of_week="sat", hour=0, minute=0),
        id="weekend_refresh", replace_existing=True
    )
    scheduler.start()
    print("Scheduler started — auto-refresh every Saturday midnight.")
    print("CineMatch ready!")

    yield

    scheduler.shutdown()
    print("CineMatch shutdown.")


app = FastAPI(title="CineMatch API", version="4.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Models ────────────────────────────────────────────────────────────────
class RecommendRequest(BaseModel):
    session_id:   str
    content_type: str
    mood_text:    Optional[str] = ""
    surprise_me:  bool = False
    top_n:        int = 10
    languages:    Optional[list[str]] = None


class InteractionRequest(BaseModel):
    session_id:   str
    content_type: str
    row_idx:      int
    genre_list:   list[str]
    liked:        bool


# ── Routes ────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    stats = get_stats()
    return {
        "status":   "ok",
        "movies":   stats["movies"],
        "tv":       stats["tv"],
        "sessions": len(sessions),
        "next_refresh": str(
            scheduler.get_job("weekend_refresh").next_run_time
            if scheduler.get_job("weekend_refresh") else "unknown"
        )
    }


@app.get("/languages")
def get_languages(content_type: str = "movie"):
    df = movies_df if content_type == "movie" else tv_df
    if df is None or df.empty or "language" not in df.columns:
        return {"languages": []}

    LANG_NAMES = {
        "EN":"English","HI":"Hindi","KO":"Korean","JA":"Japanese",
        "ES":"Spanish","FR":"French","TA":"Tamil","TE":"Telugu",
        "DE":"German","IT":"Italian","PT":"Portuguese","ZH":"Chinese",
        "RU":"Russian","AR":"Arabic","TR":"Turkish","TH":"Thai",
        "ML":"Malayalam","BN":"Bengali","ID":"Indonesian","VI":"Vietnamese",
    }
    langs  = df["language"].dropna().str.strip().str.upper().unique().tolist()
    result = [
        {"code": c, "name": LANG_NAMES.get(c, c)}
        for c in sorted(langs) if c and len(c) <= 5
    ]
    return {"languages": result}


@app.post("/recommend")
async def get_recommendations(req: RecommendRequest, bg: BackgroundTasks):
    df, vectorizer, tfidf_matrix = get_dataset(req.content_type)
    if df is None or df.empty:
        raise HTTPException(503, "Data not ready yet — please wait a moment.")

    user = get_user(req.session_id)
    ct   = req.content_type

    # Language filter
    work_df = df.copy()
    if req.languages and len(req.languages) > 0:
        langs = [l.strip().upper() for l in req.languages]
        mask  = work_df["language"].str.strip().str.upper().isin(langs)
        if mask.sum() > 0:
            work_df = work_df[mask]
        # If too few results for this language, fetch more in background
        if mask.sum() < 20:
            for lang in langs:
                bg.add_task(_bg_fetch_language, ct, lang)

    # Align indices with tfidf_matrix
    positions  = [i for i in work_df.index.tolist() if 0 <= i < tfidf_matrix.shape[0]]
    sub_matrix = tfidf_matrix[positions]
    work_df    = work_df.loc[positions].reset_index(drop=True)

    # Trigger background fetch if user is close to seeing everything
    unseen = len(work_df) - len(user.seen_set(ct) & set(work_df.index.tolist()))
    if unseen < req.top_n:
        bg.add_task(_bg_fetch_more, ct)

    results = recommend(
        df=work_df,
        tfidf_matrix=sub_matrix,
        vectorizer=vectorizer,
        user_profile=user,
        mood_text=req.mood_text,
        surprise_me=req.surprise_me,
        top_n=req.top_n,
        ct=ct,
    )

    items = []
    for idx, row in results.iterrows():
        def safe(col):
            v = row.get(col, "")
            return str(v).strip() if v and pd.notna(v) and str(v).strip() not in ["nan","None"] else ""

        poster = safe("poster_path")
        items.append({
            "row_idx":      int(idx),
            "tmdb_id":      int(row.get("tmdb_id", 0)) if pd.notna(row.get("tmdb_id")) else 0,
            "title":        safe("title"),
            "genre":        safe("genre"),
            "genre_list":   row.get("genre_list") if isinstance(row.get("genre_list"), list) else [],
            "description":  safe("description"),
            "rating":       float(row["rating"]) if pd.notna(row.get("rating")) else None,
            "release_date": safe("release_date")[:10] if safe("release_date") else "",
            "language":     safe("language").upper(),
            "poster_url":   (TMDB_IMG + poster) if poster else None,
        })

    return {
        "results":       items,
        "is_cold_start": user.is_cold_start(ct),
        "top_genres":    user.top_genres(3, ct),
        "genre_scores":  user.genre_score_map(ct),
        "stats": {
            "seen":         user.total_seen(ct),
            "liked":        user.total_liked(ct),
            "disliked":     user.total_disliked(ct),
            "interactions": user.interactions(ct),
        }
    }


@app.post("/interact")
def record_interaction(req: InteractionRequest):
    user = get_user(req.session_id)
    ct   = req.content_type
    user.record_interaction(req.row_idx, req.genre_list, req.liked, ct)
    return {
        "ok":            True,
        "is_cold_start": user.is_cold_start(ct),
        "top_genres":    user.top_genres(5, ct),
        "genre_scores":  user.genre_score_map(ct),
        "stats": {
            "seen":         user.total_seen(ct),
            "liked":        user.total_liked(ct),
            "disliked":     user.total_disliked(ct),
            "interactions": user.interactions(ct),
        }
    }


@app.post("/reset")
def reset_session(session_id: str):
    if session_id in sessions:
        sessions[session_id].full_reset()
    return {"ok": True}


@app.get("/profile/{session_id}")
def get_profile(session_id: str, content_type: str = "movie"):
    user = get_user(session_id)
    ct   = content_type
    return {
        "is_cold_start": user.is_cold_start(ct),
        "top_genres":    user.top_genres(5, ct),
        "genre_scores":  user.genre_score_map(ct),
        "stats": {
            "seen":         user.total_seen(ct),
            "liked":        user.total_liked(ct),
            "disliked":     user.total_disliked(ct),
            "interactions": user.interactions(ct),
        }
    }


@app.post("/admin/refresh")
async def admin_refresh(admin_key: str = "", pages: int = 10):
    """Manually trigger a refresh — same as Saturday auto-refresh."""
    if admin_key != ADMIN_KEY:
        raise HTTPException(403, "Forbidden")
    await weekend_refresh()
    await _bg_reload_movies()
    await _bg_reload_tv()
    return {"ok": True, "db": get_stats()}
