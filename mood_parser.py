"""
mood_parser.py — Mood to genre mapping + description keywords for TF-IDF enrichment
"""

MOOD_GENRE_MAP = {
    "happy":          ["comedy", "animation", "family", "romance", "musical"],
    "sad":            ["drama", "romance", "biography"],
    "thrilling":      ["thriller", "action", "crime", "mystery"],
    "chill":          ["comedy", "animation", "romance", "family", "documentary"],
    "romantic":       ["romance", "drama", "musical"],
    "mind-bending":   ["science fiction", "thriller", "mystery", "fantasy"],
    "dark":           ["crime", "thriller", "horror", "drama"],
    "inspiring":      ["drama", "biography", "documentary", "history"],
    "treasure hunt":  ["adventure", "action", "mystery"],
    "anime":          ["animation", "science fiction", "fantasy", "action"],
    "adventurous":    ["adventure", "action", "science fiction", "fantasy"],
    "mysterious":     ["mystery", "thriller", "crime"],
    "horror":         ["horror", "thriller", "mystery"],
    "sci-fi":         ["science fiction", "fantasy", "thriller"],
    "fantasy":        ["fantasy", "adventure", "science fiction"],
    "drama":          ["drama", "romance", "biography"],
    "crime":          ["crime", "thriller", "mystery"],
    "documentary":    ["documentary", "history", "biography"],
    "family":         ["family", "animation", "comedy"],
    "action":         ["action", "adventure", "thriller"],
    "romance":        ["romance", "drama"],
    "musical":        ["musical", "romance", "comedy", "drama"],
    "excited":        ["action", "adventure", "thriller"],
    "scared":         ["horror", "thriller", "mystery"],
    "funny":          ["comedy", "animation", "family"],
    "nostalgic":      ["family", "animation", "comedy", "drama"],
    "comedy":         ["comedy", "animation", "family"],
    "animation":      ["animation", "family", "comedy"],
    "war":            ["war", "action", "drama", "history"],
    "history":        ["history", "biography", "documentary", "drama"],
    "biography":      ["biography", "drama", "documentary", "history"],
    "psychological":  ["thriller", "mystery", "drama", "horror"],
    "suspense":       ["thriller", "mystery", "crime"],
    "supernatural":   ["horror", "fantasy", "mystery", "thriller"],
    "superhero":      ["action", "adventure", "science fiction", "fantasy"],
    "spy":            ["action", "thriller", "crime"],
    "heist":          ["crime", "action", "thriller"],
    "dystopian":      ["science fiction", "thriller", "drama", "action"],
    "survival":       ["action", "adventure", "thriller", "science fiction"],
    "love":           ["romance", "drama"],
    "friendship":     ["comedy", "drama", "family", "animation"],
    "revenge":        ["action", "thriller", "crime", "drama"],
    "sports":         ["drama", "biography", "action", "comedy"],
    "gangster":       ["crime", "action", "drama"],
    "mythology":      ["fantasy", "adventure", "history", "animation"],
    "medieval":       ["fantasy", "history", "action", "adventure"],
    "time travel":    ["science fiction", "thriller", "adventure", "fantasy"],
    "apocalypse":     ["science fiction", "action", "thriller", "horror"],
    "vampire":        ["horror", "fantasy", "romance", "thriller"],
    "zombie":         ["horror", "action", "thriller", "science fiction"],
    "ghost":          ["horror", "mystery", "thriller"],
    "paranormal":     ["horror", "mystery", "thriller", "fantasy"],
}

# Description-level keywords for richer TF-IDF mood matching
# These words appear in movie DESCRIPTIONS — not just genre tags
MOOD_DESC_KEYWORDS = {
    "happy":        ["joyful", "cheerful", "laughter", "uplifting", "heartwarming", "delightful", "fun", "celebration"],
    "sad":          ["grief", "loss", "heartbreak", "tragedy", "sorrow", "tears", "devastating", "mourning", "longing"],
    "thrilling":    ["suspense", "tension", "danger", "threat", "conspiracy", "countdown", "pursuit", "hunted"],
    "chill":        ["relaxing", "lighthearted", "peaceful", "cozy", "warm", "gentle", "feel-good", "easygoing"],
    "romantic":     ["love story", "falling in love", "passion", "soulmate", "chemistry", "romance", "devotion"],
    "mind-bending": ["twist", "reality", "illusion", "perception", "consciousness", "identity", "philosophy", "alternate"],
    "dark":         ["dark", "corruption", "brutal", "sinister", "gritty", "nihilistic", "bleak", "disturbing"],
    "inspiring":    ["inspiring", "triumph", "overcome", "courage", "determination", "resilience", "achievement"],
    "horror":       ["terrifying", "haunting", "nightmare", "dread", "fear", "terror", "evil", "possessed", "creepy"],
    "adventurous":  ["journey", "quest", "expedition", "explore", "discovery", "wilderness", "survival", "uncharted"],
    "mysterious":   ["secret", "hidden", "investigation", "clue", "suspect", "conspiracy", "enigmatic", "unsolved"],
    "funny":        ["hilarious", "laugh", "humor", "witty", "absurd", "slapstick", "parody", "quirky"],
    "action":       ["battle", "fight", "explosion", "combat", "warrior", "soldier", "mission", "showdown"],
    "crime":        ["murder", "heist", "gang", "mafia", "detective", "police", "criminal", "cartel"],
    "sci-fi":       ["space", "alien", "robot", "future", "technology", "AI", "galaxy", "dystopia", "android"],
    "fantasy":      ["magic", "wizard", "dragon", "enchanted", "mythical", "realm", "sorcerer", "prophecy"],
    "romance":      ["love", "romance", "passion", "couple", "heart", "soulmate", "attraction", "feelings"],
    "documentary":  ["documentary", "true story", "real events", "investigation", "archive", "footage", "interview"],
    "family":       ["family", "children", "parents", "wholesome", "childhood", "bonding", "heartwarming"],
    "musical":      ["music", "song", "dance", "concert", "singing", "performance", "melody", "stage"],
    "war":          ["war", "battle", "soldier", "military", "invasion", "resistance", "heroism", "sacrifice"],
    "anime":        ["anime", "ninja", "samurai", "mecha", "supernatural power", "tournament", "spirit"],
}


def parse_mood(mood_text: str) -> list:
    """Returns genre list for mood-based filtering."""
    mood_lower = mood_text.lower()
    matched    = set()
    for keyword in sorted(MOOD_GENRE_MAP.keys(), key=len, reverse=True):
        if keyword in mood_lower:
            matched.update(MOOD_GENRE_MAP[keyword])
    if not matched:
        for word in mood_lower.split():
            for kw, genres in MOOD_GENRE_MAP.items():
                if word in kw or kw in word:
                    matched.update(genres)
    return list(matched)


def get_description_keywords(mood_text: str) -> list:
    """Returns emotional description keywords for enriched TF-IDF vector."""
    mood_lower = mood_text.lower()
    keywords   = []
    for mood_key, kw_list in MOOD_DESC_KEYWORDS.items():
        if mood_key in mood_lower or mood_lower in mood_key:
            keywords.extend(kw_list)
    if not keywords:
        for word in mood_lower.split():
            for mood_key, kw_list in MOOD_DESC_KEYWORDS.items():
                if word in mood_key or mood_key in word:
                    keywords.extend(kw_list)
    return list(set(keywords))


def filter_by_mood(df, mood_genres: list):
    if not mood_genres:
        return df
    mask = df['genre_list'].apply(
        lambda g: any(mg.lower() in [x.lower() for x in g] for mg in mood_genres)
    )
    filtered = df[mask]
    return filtered if len(filtered) >= 20 else df


def get_time_boost(hour: int) -> list:
    if 6  <= hour < 12: return ["family", "animation", "comedy", "musical"]
    if 12 <= hour < 17: return ["adventure", "action", "comedy", "science fiction"]
    if 17 <= hour < 21: return ["drama", "thriller", "romance", "crime"]
    return ["thriller", "horror", "crime", "mystery", "science fiction"]
