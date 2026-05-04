"""
user_profile.py — Per-user taste tracking
Separate profiles for movies and TV shows.
Uses row_idx (stable within session) for seen tracking.
"""

from collections import defaultdict


class UserProfile:

    def __init__(self):
        self.movie_scores   = defaultdict(float)
        self.tv_scores      = defaultdict(float)
        self.movie_seen     = set()
        self.tv_seen        = set()
        self.movie_liked    = set()
        self.tv_liked       = set()
        self.movie_disliked = set()
        self.tv_disliked    = set()
        self.movie_count    = 0
        self.tv_count       = 0
        self.mood_history   = []

    def _scores(self, ct): return self.movie_scores if ct == "movie" else self.tv_scores
    def _seen(self, ct):   return self.movie_seen   if ct == "movie" else self.tv_seen
    def _liked(self, ct):  return self.movie_liked  if ct == "movie" else self.tv_liked
    def _disliked(self, ct): return self.movie_disliked if ct == "movie" else self.tv_disliked
    def _count(self, ct):  return self.movie_count  if ct == "movie" else self.tv_count

    def record_interaction(self, row_idx: int, genre_list: list, liked: bool, ct: str = "movie"):
        count  = self._count(ct)
        weight = (1.5 if liked else -0.7) * min(1.0 + count * 0.05, 2.0)
        for genre in genre_list:
            self._scores(ct)[genre.lower()] += weight
        self._seen(ct).add(row_idx)
        (self._liked(ct) if liked else self._disliked(ct)).add(row_idx)
        if ct == "movie": self.movie_count += 1
        else:             self.tv_count    += 1

    def mark_seen(self, indices: list, ct: str = "movie"):
        self._seen(ct).update(indices)

    def record_mood(self, mood: str):
        if mood: self.mood_history.append(mood.lower())

    def score_item(self, genre_list: list, ct: str = "movie") -> float:
        if self._count(ct) == 0: return 0.0
        scores = self._scores(ct)
        raw    = sum(scores.get(g.lower(), 0.0) for g in genre_list)
        max_s  = max((abs(v) for v in scores.values()), default=1.0)
        return raw / max_s if max_s > 0 else raw

    def is_cold_start(self, ct: str = "movie") -> bool:
        return self._count(ct) < 5

    def seen_set(self, ct: str = "movie") -> set:
        return self._seen(ct)

    def top_genres(self, n: int = 5, ct: str = "movie") -> list:
        return [g for g, s in sorted(self._scores(ct).items(), key=lambda x: x[1], reverse=True) if s > 0][:n]

    def bottom_genres(self, n: int = 3, ct: str = "movie") -> list:
        return [g for g, s in sorted(self._scores(ct).items(), key=lambda x: x[1]) if s < 0][:n]

    def genre_score_map(self, ct: str = "movie") -> dict:
        return dict(self._scores(ct))

    def interactions(self, ct: str = "movie") -> int:
        return self._count(ct)

    def total_seen(self, ct: str = "movie") -> int:
        return len(self._seen(ct))

    def total_liked(self, ct: str = "movie") -> int:
        return len(self._liked(ct))

    def total_disliked(self, ct: str = "movie") -> int:
        return len(self._disliked(ct))

    def reset_seen(self, ct: str = "movie"):
        self._seen(ct).clear()

    def full_reset(self):
        self.__init__()
