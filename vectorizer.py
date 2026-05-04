"""
vectorizer.py — TF-IDF builder + mood vectorizer
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import pickle
import os


def build_tfidf(df, cache_path: str = "data/tfidf_cache.pkl", force_rebuild: bool = False):
    """Build TF-IDF matrix from combined column. Atomic write to avoid uvicorn reload."""
    if os.path.exists(cache_path) and not force_rebuild:
        with open(cache_path, 'rb') as f:
            cache = pickle.load(f)
        print(f"TF-IDF loaded from cache: {cache_path}")
        return cache['vectorizer'], cache['matrix']

    print(f"Building TF-IDF for {len(df)} rows…")
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 3),
        max_features=20000,
        stop_words='english',
        min_df=1,
        sublinear_tf=True,
        strip_accents='unicode',
        analyzer='word',
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9\-]{1,}\b",
    )
    matrix = vectorizer.fit_transform(df['combined'])

    # Atomic write — prevents uvicorn from reloading on .pkl write
    os.makedirs(os.path.dirname(cache_path) if os.path.dirname(cache_path) else ".", exist_ok=True)
    tmp = cache_path + ".tmp"
    with open(tmp, 'wb') as f:
        pickle.dump({'vectorizer': vectorizer, 'matrix': matrix}, f)
    os.replace(tmp, cache_path)

    print(f"TF-IDF built: {matrix.shape[0]} x {matrix.shape[1]}")
    return vectorizer, matrix


def vectorize_mood(mood_text: str, vectorizer) -> np.ndarray:
    """
    Enrich mood text with description keywords for deeper matching.
    Combined field = title + genre×2 + description
    Mood vector   = mood×3 + desc_keywords×2
    This ensures cosine similarity captures EMOTIONAL TONE not just genre words.
    """
    from mood_parser import get_description_keywords
    keywords = get_description_keywords(mood_text)
    enriched = (mood_text + " ") * 3 + " ".join(keywords) + " " + " ".join(keywords)
    try:
        return vectorizer.transform([enriched])
    except Exception:
        return vectorizer.transform([mood_text])
