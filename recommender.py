"""
recommender.py — Core recommendation engine
Mood text → TF-IDF cosine similarity on (title + genre×2 + description)
+ user personalisation based on genre scores
"""

import numpy as np
from datetime import datetime
from sklearn.metrics.pairwise import cosine_similarity

from mood_parser import parse_mood, filter_by_mood, get_time_boost
from vectorizer  import vectorize_mood

RESULT_COLS = [
    'tmdb_id', 'title', 'genre', 'genre_list', 'description',
    'rating', 'release_date', 'language', 'poster_path', 'final_score'
]


def recommend(df, tfidf_matrix, vectorizer, user_profile,
              mood_text=None, surprise_me=False, top_n=10, ct="movie"):
    """
    Main recommendation function.
    df has clean 0-based index aligned with tfidf_matrix rows.
    """
    hour       = datetime.now().hour
    time_boost = get_time_boost(hour)
    seen       = user_profile.seen_set(ct)

    # ── SURPRISE ME ───────────────────────────────────────────────────────
    if surprise_me or not mood_text or not mood_text.strip():
        cands = df[~df.index.isin(seen)].copy()
        if len(cands) == 0:
            user_profile.reset_seen(ct)
            cands = df.copy()
        cands['final_score'] = cands['popularity_score'].fillna(0)
        cands = _time_boost(cands, time_boost)
        cands = _user_boost(cands, user_profile, ct)
        cands = _diversity(cands)
        results = cands.sort_values('final_score', ascending=False).head(top_n)
        user_profile.mark_seen(results.index.tolist(), ct)
        return _cols(results, df)

    # ── MOOD-BASED ────────────────────────────────────────────────────────
    user_profile.record_mood(mood_text)
    mood_genres = parse_mood(mood_text)

    # Step 1: filter by mood genre
    cands = filter_by_mood(df, mood_genres)
    # Step 2: exclude already seen
    cands = cands[~cands.index.isin(seen)].copy()

    # Fallback if too few
    if len(cands) < top_n:
        cands = df[~df.index.isin(seen)].copy()
    # Fallback if user has seen everything
    if len(cands) < top_n:
        user_profile.reset_seen(ct)
        cands = filter_by_mood(df, mood_genres)
        if len(cands) < top_n:
            cands = df.copy()

    # Step 3: TF-IDF cosine similarity
    # mood vector = mood text × 3 + description keywords × 2
    # This matches the combined field (title + genre×2 + description)
    mood_vec = vectorize_mood(mood_text, vectorizer)
    indices  = [i for i in cands.index.tolist() if 0 <= i < tfidf_matrix.shape[0]]
    if not indices:
        indices = list(range(min(top_n, tfidf_matrix.shape[0])))

    sim_scores = cosine_similarity(mood_vec, tfidf_matrix[indices]).flatten()
    cands      = df.loc[indices].copy()

    cands['mood_score']       = sim_scores
    cands['popularity_score'] = cands['popularity_score'].fillna(0)
    cands['user_score']       = cands['genre_list'].apply(
        lambda g: user_profile.score_item(g, ct)
    )

    # Normalise each score to 0–1
    for col in ['mood_score', 'popularity_score', 'user_score']:
        mx = cands[col].max()
        if mx > 0: cands[col] /= mx

    # Composite score — shifts after cold start
    if user_profile.is_cold_start(ct):
        # Cold start: mood + popularity only
        cands['final_score'] = (
            0.65 * cands['mood_score'] +
            0.35 * cands['popularity_score']
        )
    else:
        # Personalised: mood + user taste + popularity
        cands['final_score'] = (
            0.50 * cands['mood_score'] +
            0.35 * cands['user_score'] +
            0.15 * cands['popularity_score']
        )

    cands = _dislike_penalty(cands, user_profile, ct)
    cands = _time_boost(cands, time_boost)
    cands = _diversity(cands)

    results = cands.sort_values('final_score', ascending=False).head(top_n)
    user_profile.mark_seen(results.index.tolist(), ct)
    return _cols(results, df)


# ── Helpers ────────────────────────────────────────────────────────────────

def _cols(results, df):
    cols = [c for c in RESULT_COLS if c in df.columns]
    return results[cols]


def _time_boost(df, time_genres, boost=0.04):
    if 'final_score' not in df.columns:
        df['final_score'] = df['popularity_score'].fillna(0)
    df['final_score'] += df['genre_list'].apply(
        lambda g: boost if any(t in [x.lower() for x in g] for t in time_genres) else 0.0
    )
    return df


def _user_boost(df, user_profile, ct, boost=0.06):
    top = user_profile.top_genres(5, ct)
    if not top: return df
    if 'final_score' not in df.columns:
        df['final_score'] = df['popularity_score'].fillna(0)
    df['final_score'] += df['genre_list'].apply(
        lambda g: boost if any(t in [x.lower() for x in g] for t in top) else 0.0
    )
    return df


def _dislike_penalty(df, user_profile, ct, penalty=0.08):
    bad = user_profile.bottom_genres(3, ct)
    if not bad: return df
    if 'final_score' not in df.columns:
        df['final_score'] = df['popularity_score'].fillna(0)
    df['final_score'] -= df['genre_list'].apply(
        lambda g: penalty * sum(1 for x in g if x.lower() in bad)
    )
    return df


def _diversity(df):
    """Penalise repeated genres — ensures variety in top results."""
    if 'final_score' not in df.columns: return df
    seen_genres, penalty_map = set(), {}
    for idx in df.sort_values('final_score', ascending=False).index:
        genres  = set(x.lower() for x in df.loc[idx, 'genre_list'])
        overlap = len(genres & seen_genres)
        penalty_map[idx] = overlap * 0.015
        seen_genres.update(genres)
    df['final_score'] -= df.index.map(lambda i: penalty_map.get(i, 0))
    return df
