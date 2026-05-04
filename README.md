<p align="center">
  <img src="https://img.shields.io/badge/CineMatch-v4.0.0-blueviolet?style=for-the-badge" alt="version"/>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="python"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="fastapi"/>
  <img src="https://img.shields.io/badge/TMDB-01B4E4?style=for-the-badge&logo=themoviedatabase&logoColor=white" alt="tmdb"/>
</p>

# 🎬 CineMatch — Mood-Powered Recommendation System

> **AI-driven movie & TV show recommendation engine** that matches your emotional state to content using NLP-based description analysis, TF-IDF cosine similarity, and real-time user personalisation.

CineMatch goes beyond basic genre filtering — it analyses movie/TV show **descriptions** at a semantic level, maps your mood to emotional keywords, and continuously learns your taste through like/dislike interactions. The system auto-fetches 1,000+ titles from TMDB on first run and refreshes every weekend.

---

## 📑 Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Architecture Overview](#-architecture-overview)
- [Project Structure](#-project-structure)
- [Module Breakdown](#-module-breakdown)
- [Recommendation Algorithm](#-recommendation-algorithm)
- [API Reference](#-api-reference)
- [Data Pipeline](#-data-pipeline)
- [Frontend](#-frontend)
- [Installation & Setup](#-installation--setup)
- [Configuration](#-configuration)
- [Screenshots](#-screenshots)
- [Future Enhancements](#-future-enhancements)
- [License](#-license)

---

## ✨ Features

| Feature | Description |
|---|---|
| **Mood-Based Matching** | 22 pre-built moods + free-text input; maps emotions to genres AND description-level keywords |
| **TF-IDF Cosine Similarity** | NLP engine matches mood vectors against title+genre+description combined text using n-gram analysis |
| **Adaptive Personalisation** | Separate taste profiles for Movies & TV; genre scores evolve with every like/dislike interaction |
| **Cold Start → Personalised** | First 5 interactions use mood+popularity; after that, user taste weights kick in (50/35/15 split) |
| **Time-of-Day Awareness** | Morning → Family/Comedy; Afternoon → Action/Adventure; Evening → Drama/Thriller; Night → Horror/Mystery |
| **Diversity Enforcement** | Penalises repeated genres in top results to ensure variety |
| **Dislike Penalty** | Actively suppresses genres the user has downvoted |
| **Auto Data Pipeline** | First run fetches ~500 movies + ~500 TV shows from TMDB; Saturday midnight auto-refresh adds new releases |
| **On-Demand Expansion** | When user exhausts content, backend auto-fetches more pages in the background |
| **Language Filtering** | Filter by 20+ languages; if results are scarce, triggers background fetch for that language |
| **Surprise Me Mode** | Random picks weighted by popularity + user taste (no mood required) |
| **22 Mood Themes** | Full CSS theme switching — background, accent, glass effects all change per mood |
| **Glassmorphism UI** | Modern dark design with blur effects, animated gradients, noise textures |
| **Session Persistence** | UUID-based sessions stored in localStorage; server-side profile tracking |
| **PWA Ready** | Manifest + service worker registration for installable web app |
| **Responsive Design** | Desktop sidebar collapses on mobile; poster cards adapt to screen size |

---

## 🛠 Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| **FastAPI** | Async REST API framework |
| **Uvicorn** | ASGI server with hot-reload |
| **Pandas** | DataFrame operations for data processing |
| **scikit-learn** | TF-IDF vectorisation + cosine similarity |
| **NumPy** | Numerical operations |
| **httpx** | Async HTTP client for TMDB API calls |
| **APScheduler** | Cron-based weekend auto-refresh |
| **SQLite** | Lightweight embedded database |
| **Pickle** | TF-IDF matrix caching |

### Frontend
| Technology | Purpose |
|---|---|
| **Vanilla HTML5** | Semantic structure with PWA meta tags |
| **Vanilla CSS** | 900+ lines — glassmorphism, 22 mood themes, animations |
| **Vanilla JavaScript** | 516 lines — SPA navigation, API integration, dynamic rendering |
| **Google Fonts** | Playfair Display (headings) + DM Sans (body) |

### External API
| Service | Usage |
|---|---|
| **TMDB API v3** | Movie/TV metadata, genres, posters, popularity scores |

---

## 🏗 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (SPA)                           │
│  index.html + style.css + app.js                                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                      │
│  │ Step 1:  │→ │ Step 2:  │→ │ Step 3:  │                      │
│  │ Content  │  │ Mood +   │  │ Results  │                      │
│  │ Type     │  │ Language │  │ + Rate   │                      │
│  └──────────┘  └──────────┘  └──────────┘                      │
│        ↕ REST API (fetch)        ↕                              │
├─────────────────────────────────────────────────────────────────┤
│                     FASTAPI BACKEND                             │
│  main.py (Routes + Lifespan + Scheduler)                        │
│     │                                                           │
│     ├── /recommend  → recommender.py → mood_parser.py           │
│     │                    ↕                  ↕                   │
│     │               vectorizer.py    (mood→genre mapping)       │
│     │                    ↕                                      │
│     │               TF-IDF Matrix (cosine similarity)           │
│     │                    ↕                                      │
│     │              user_profile.py (taste tracking)              │
│     │                                                           │
│     ├── /interact   → user_profile.py (record like/dislike)     │
│     ├── /languages  → DataFrame query                           │
│     ├── /health     → DB stats + scheduler info                 │
│     └── /profile    → User taste data                           │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                      DATA LAYER                                 │
│  database.py → SQLite (data/cinematch.db)                       │
│       ↕                                                         │
│  preprocessor.py → Pandas DataFrames                            │
│       ↕                                                         │
│  vectorizer.py → TF-IDF cache (data/tfidf_*.pkl)                │
│       ↕                                                         │
│  TMDB API (auto-fetch on startup + weekly refresh)              │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
CineMatch/
├── main.py              # FastAPI app — routes, lifespan, scheduler (324 lines)
├── database.py          # SQLite setup + TMDB fetch pipeline (300 lines)
├── preprocessor.py      # Load & clean data from SQLite → DataFrame (69 lines)
├── vectorizer.py        # TF-IDF builder + mood vector enrichment (57 lines)
├── recommender.py       # Core recommendation engine (158 lines)
├── mood_parser.py       # Mood→genre mapping + description keywords (133 lines)
├── user_profile.py      # Per-user taste tracking with genre scores (86 lines)
├── index.html           # Frontend SPA shell — 3-step wizard (176 lines)
├── app.js               # Frontend logic — navigation, API, rendering (516 lines)
├── style.css            # Complete stylesheet — 22 mood themes (325 lines)
├── requirements.txt     # Python dependencies
├── data/
│   ├── cinematch.db     # SQLite database (~2.6 MB, auto-created)
│   ├── tfidf_movies.pkl # Cached TF-IDF matrix for movies (~1.6 MB)
│   └── tfidf_tv.pkl     # Cached TF-IDF matrix for TV shows (~1.5 MB)
└── venv/                # Python virtual environment
```

**Total Backend**: ~1,127 lines of Python  
**Total Frontend**: ~1,017 lines (HTML + JS + CSS)

---

## 🔍 Module Breakdown

### 1. `main.py` — API Server & Orchestrator

The FastAPI application entry point handling the full application lifecycle.

**Key Responsibilities:**
- **Lifespan Management**: Initialises DB, triggers first-run TMDB fetch if DB is empty (<50 titles), loads DataFrames, builds TF-IDF matrices, starts the APScheduler
- **CORS Middleware**: Allows all origins for local development
- **Session Management**: In-memory `dict[str, UserProfile]` keyed by UUID
- **Background Tasks**: Auto-fetches more content when user exhausts the catalog or picks a rare language
- **Scheduled Refresh**: APScheduler CronTrigger runs every Saturday at midnight

**Routes:**
| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Server status, DB counts, next refresh time |
| `GET` | `/languages` | Available languages for content type |
| `POST` | `/recommend` | Main recommendation endpoint |
| `POST` | `/interact` | Record like/dislike interaction |
| `POST` | `/reset` | Reset user session |
| `GET` | `/profile/{sid}` | Get user taste profile |
| `POST` | `/admin/refresh` | Manual refresh (admin key required) |

---

### 2. `database.py` — Data Pipeline & Storage

Manages SQLite persistence and all TMDB API interactions.

**Schema:**
```sql
CREATE TABLE titles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    tmdb_id       INTEGER UNIQUE,
    content_type  TEXT NOT NULL,        -- 'movie' or 'tv'
    title         TEXT NOT NULL,
    description   TEXT,
    genre         TEXT,                 -- "Action, Drama" (display)
    genre_list    TEXT,                 -- '["action","drama"]' (JSON)
    rating        REAL,
    release_date  TEXT,
    language      TEXT,                 -- "EN", "HI", "KO", etc.
    poster_path   TEXT,                 -- TMDB poster path
    popularity    REAL,
    combined      TEXT,                 -- title + genre×2 + description (cleaned)
    created_at    TEXT DEFAULT (datetime('now'))
);

CREATE TABLE meta (
    key TEXT PRIMARY KEY,
    val TEXT                            -- tracks refresh timestamps, pages fetched
);
```

**TMDB Endpoints Used:**
- Movies: `/movie/popular`, `/movie/top_rated`, `/movie/now_playing`, `/movie/upcoming`
- TV: `/tv/popular`, `/tv/top_rated`, `/tv/on_the_air`, `/tv/airing_today`
- Language-specific: `/discover/{type}?with_original_language={code}`

**Key Design Decisions:**
- **Upsert pattern**: `INSERT ... ON CONFLICT(tmdb_id) DO UPDATE` prevents duplicates
- **Batch concurrency**: 5 concurrent requests with retry logic (3 attempts) and rate-limit handling (429 backoff)
- **Combined field**: `title + (genre × 2) + description` — genre repeated for stronger TF-IDF signal
- **Text cleaning**: Lowercased, special chars removed, whitespace normalised
- **Polite fetching**: 250ms delay between batches to respect TMDB rate limits

---

### 3. `preprocessor.py` — Data Loading & Feature Engineering

Loads raw SQLite data into analysis-ready Pandas DataFrames.

**Processing Pipeline:**
1. Load from SQLite filtered by `content_type`
2. Parse `genre_list` from JSON string to Python list
3. Convert rating to numeric, fill NaN with median
4. Extract `release_year` from `release_date`
5. Compute **popularity_score** = `0.5 × rating_norm + 0.2 × year_norm + 0.3 × tmdb_popularity_norm`
6. Clean text fields (strip, fill defaults)
7. Drop entries with descriptions < 10 chars
8. Deduplicate by title

---

### 4. `vectorizer.py` — TF-IDF Engine

Builds and caches the TF-IDF matrix used for cosine similarity matching.

**TF-IDF Configuration:**
```python
TfidfVectorizer(
    ngram_range=(1, 3),         # Unigrams, bigrams, trigrams
    max_features=20000,         # Top 20K features
    stop_words='english',       # Remove common English words
    min_df=1,                   # Include rare terms
    sublinear_tf=True,          # Apply log normalisation
    strip_accents='unicode',    # Handle international characters
    token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9\-]{1,}\b"  # Min 2-char tokens
)
```

**Mood Vector Enrichment:**
```
Mood Vector = (mood_text × 3) + (description_keywords × 2)
```
This ensures the cosine similarity captures **emotional tone**, not just genre words.

**Caching:** Atomic write (`.tmp` → `os.replace`) prevents uvicorn hot-reload from triggering on pickle writes.

---

### 5. `recommender.py` — Recommendation Engine

The core scoring algorithm with multiple signal fusion.

**Scoring Formula:**

| Phase | Mood Score | User Score | Popularity |
|---|---|---|---|
| **Cold Start** (< 5 interactions) | 65% | 0% | 35% |
| **Personalised** (≥ 5 interactions) | 50% | 35% | 15% |

**Pipeline:**
1. **Mood Parsing** → Extract matching genres from mood text
2. **Genre Filtering** → Filter DataFrame to mood-relevant titles
3. **Seen Exclusion** → Remove already-shown titles
4. **TF-IDF Similarity** → Cosine similarity between mood vector and title vectors
5. **User Score** → Genre preference score from interaction history
6. **Normalisation** → Scale all scores to 0–1
7. **Composite Score** → Weighted combination (formula above)
8. **Dislike Penalty** → -0.08 per disliked genre match
9. **Time Boost** → +0.04 for time-appropriate genres
10. **Diversity Penalty** → -0.015 per overlapping genre in ranked results

**Surprise Me Mode:** Skips mood/TF-IDF, uses popularity + user taste + time boost + diversity.

---

### 6. `mood_parser.py` — Natural Language Mood Processing

Maps user mood input to genres and description-level keywords.

**Mood-Genre Map:** 38 mood keywords mapped to genre lists:
```
"happy"     → ["comedy", "animation", "family", "romance", "musical"]
"dark"      → ["crime", "thriller", "horror", "drama"]
"sci-fi"    → ["science fiction", "fantasy", "thriller"]
"superhero" → ["action", "adventure", "science fiction", "fantasy"]
...
```

**Description Keywords:** Emotional vocabulary that appears in movie descriptions:
```
"thrilling" → ["suspense", "tension", "danger", "threat", "conspiracy", ...]
"horror"    → ["terrifying", "haunting", "nightmare", "dread", "evil", ...]
```

**Matching Strategy:** Longest-match-first with fuzzy fallback (partial word matching).

**Time-of-Day Boost:**
| Time | Boosted Genres |
|---|---|
| 6 AM – 12 PM | Family, Animation, Comedy, Musical |
| 12 PM – 5 PM | Adventure, Action, Comedy, Sci-Fi |
| 5 PM – 9 PM | Drama, Thriller, Romance, Crime |
| 9 PM – 6 AM | Thriller, Horror, Crime, Mystery, Sci-Fi |

---

### 7. `user_profile.py` — Personalisation Engine

Tracks per-user taste with separate profiles for movies and TV shows.

**Interaction Scoring:**
```python
weight = (1.5 if liked else -0.7) × min(1.0 + count × 0.05, 2.0)
```
- Likes have 2× the impact of dislikes
- Weight increases with interaction count (up to 2× multiplier)
- Each genre in the title receives the weight

**Cold Start Threshold:** 5 interactions per content type.

**Key Methods:**
| Method | Description |
|---|---|
| `record_interaction()` | Update genre scores based on like/dislike |
| `score_item()` | Compute preference score for a title's genres |
| `top_genres(n)` | Return top N positive-scored genres |
| `bottom_genres(n)` | Return N most negative-scored genres |
| `is_cold_start()` | True if < 5 interactions |
| `seen_set()` | Set of already-shown row indices |

---

## 🌐 API Reference

### `POST /recommend`

**Request Body:**
```json
{
  "session_id": "uuid-string",
  "content_type": "movie",
  "mood_text": "something dark and psychological",
  "surprise_me": false,
  "top_n": 10,
  "languages": ["EN", "KO"]
}
```

**Response:**
```json
{
  "results": [
    {
      "row_idx": 42,
      "tmdb_id": 278,
      "title": "The Shawshank Redemption",
      "genre": "Drama, Crime",
      "genre_list": ["drama", "crime"],
      "description": "Imprisoned in the 1940s...",
      "rating": 8.7,
      "release_date": "1994-09-23",
      "language": "EN",
      "poster_url": "https://image.tmdb.org/t/p/w300/..."
    }
  ],
  "is_cold_start": true,
  "top_genres": ["drama", "thriller"],
  "genre_scores": {"drama": 3.0, "thriller": 1.5},
  "stats": {
    "seen": 10,
    "liked": 3,
    "disliked": 1,
    "interactions": 4
  }
}
```

### `POST /interact`
```json
{
  "session_id": "uuid-string",
  "content_type": "movie",
  "row_idx": 42,
  "genre_list": ["drama", "crime"],
  "liked": true
}
```

### `GET /health`
Returns server status, DB counts, active sessions, and next scheduled refresh time.

### `GET /languages?content_type=movie`
Returns available language codes with human-readable names.

### `GET /profile/{session_id}?content_type=movie`
Returns the user's taste profile for the specified content type.

### `POST /reset?session_id=uuid`
Clears the user's profile and interaction history.

---

## 🎨 Frontend

### 3-Step Wizard Flow:
1. **Choose Content Type** → Movie or Web Series (card selection)
2. **Choose Mood** → 22 mood buttons + free-text input + language filter
3. **Results** → Ranked cards with poster, rating, description, like/dislike

### Design System:
- **Typography**: Playfair Display (display) + DM Sans (body)
- **Theme Engine**: 22 CSS mood themes — each overrides 15+ CSS custom properties (background orbs, accent colours, glass tints, text shades)
- **Glass Morphism**: `backdrop-filter: blur(24px) saturate(200%)` on sidebar and cards
- **Animations**: `fadeUp`, `cardSlide`, `spin`, `toastIn/Out` keyframe animations
- **Background**: Triple radial gradient orbs + dot grid overlay + SVG noise layer

### Session Management:
- UUID generated via `crypto.randomUUID()`, stored in `localStorage`
- Sent with every API request as `session_id`
- "Start Over" clears localStorage and resets server-side profile

---

## ⚡ Installation & Setup

### Prerequisites
- **Python 3.10+**
- **pip** (Python package manager)
- Internet connection (for TMDB API on first run)

### Steps

```bash
# 1. Clone/navigate to the project
cd CineMatch

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Start the server
uvicorn main:app --reload --reload-exclude "data/*"
```

### First Run
On first startup, the server will:
1. Create `data/cinematch.db` (SQLite database)
2. Fetch ~500 movies + ~500 TV shows from TMDB (~2 minutes)
3. Build TF-IDF matrices and cache them as `.pkl` files
4. Print `CineMatch ready!` when complete

### Access the App
- **API**: http://127.0.0.1:8000
- **API Docs**: http://127.0.0.1:8000/docs (Swagger UI)
- **Frontend**: Open `index.html` in a browser (or serve via a static file server)

---

## ⚙ Configuration

| Variable | Default | Description |
|---|---|---|
| `TMDB_API_KEY` | Built-in key | TMDB API key (env var override) |
| `DB_PATH` | `data/cinematch.db` | SQLite database path |
| `ADMIN_KEY` | `cinematch-admin` | Admin refresh endpoint key |
| `INITIAL_PAGES` | 25 | Pages fetched on first run (~500 titles) |
| `REFRESH_PAGES` | 10 | Pages fetched per weekend refresh (~200 titles) |
| `BATCH_SIZE` | 5 | Concurrent TMDB API requests |

---

## 🔮 Future Enhancements

- [ ] Collaborative filtering (user-to-user similarity)
- [ ] Persistent user profiles with authentication
- [ ] Trailer integration (YouTube/TMDB videos)
- [ ] Watchlist / favourites feature
- [ ] Advanced filtering (year range, rating threshold)
- [ ] Server-side rendering for SEO
- [ ] Docker containerisation
- [ ] Production database (PostgreSQL)
- [ ] Rate limiting and API key management
- [ ] Multi-language UI support

---

## 📄 License

This project is for educational and personal use. TMDB data is used under the [TMDB API Terms of Use](https://www.themoviedb.org/documentation/api/terms-of-use).

---

<p align="center">
  <b>Built with ❤️ using FastAPI + scikit-learn + TMDB</b><br/>
  <sub>CineMatch v4.0.0 — Mood-Powered Recommendations</sub>
</p>
