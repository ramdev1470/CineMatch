"""
preprocessor.py — Load data from SQLite into DataFrame
"""

import pandas as pd
import json
import re
from database import get_db


def clean_text(text: str) -> str:
    text = str(text).lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def load_from_db(content_type: str) -> pd.DataFrame:
    conn = get_db()
    df   = pd.read_sql_query(
        "SELECT * FROM titles WHERE content_type=?",
        conn, params=(content_type,)
    )
    conn.close()

    if df.empty:
        print(f"Warning: No {content_type} data in DB yet.")
        return pd.DataFrame()

    # Parse genre_list JSON
    df['genre_list'] = df['genre_list'].apply(
        lambda g: json.loads(g) if isinstance(g, str) and g.startswith('[') else []
    )

    # Rating
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce')
    df['rating'] = df['rating'].fillna(df['rating'].median())

    # Release year
    df['release_year'] = pd.to_datetime(
        df['release_date'], errors='coerce'
    ).dt.year.fillna(0).astype(int)

    # Popularity score = 50% rating + 20% recency + 30% TMDB popularity
    rating_norm = df['rating'] / df['rating'].max() if df['rating'].max() > 0 else df['rating']
    year_norm   = df['release_year'].rank(pct=True)
    pop_norm    = df['popularity'] / df['popularity'].max() if df['popularity'].max() > 0 else 0
    df['popularity_score'] = 0.5 * rating_norm + 0.2 * year_norm + 0.3 * pop_norm

    # Clean text fields
    df['title']       = df['title'].fillna('').str.strip()
    df['description'] = df['description'].fillna('').str.strip()
    df['genre']       = df['genre'].fillna('Drama')
    df['combined']    = df['combined'].fillna('').apply(clean_text)

    # Drop empty descriptions, deduplicate
    df = df[df['description'].str.len() > 10].copy()
    df = df.drop_duplicates(subset='title', keep='first').reset_index(drop=True)

    print(f"Loaded {len(df)} {content_type} records.")
    return df


def load_movies() -> pd.DataFrame:
    return load_from_db("movie")


def load_tvshows() -> pd.DataFrame:
    return load_from_db("tv")
