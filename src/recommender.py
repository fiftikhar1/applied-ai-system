import csv
import logging
import math
import re
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

_NUMERIC_DEFAULTS = {
    "energy": 0.5,
    "tempo_bpm": 0.0,
    "valence": 0.5,
    "danceability": 0.5,
    "acousticness": 0.5,
}
_SONG_FIELDS = {
    "id",
    "title",
    "artist",
    "genre",
    "mood",
    "energy",
    "tempo_bpm",
    "valence",
    "danceability",
    "acousticness",
}


@dataclass
class Song:
    """Represents a song and its attributes."""

    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float


@dataclass
class UserProfile:
    """Represents a user's taste preferences."""

    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: bool


def _as_mapping(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    if hasattr(value, "__dict__"):
        return vars(value)
    return {}


def _safe_float(value: Any, default: float, field: str) -> float:
    try:
        result = float(value)
        if math.isfinite(result):
            return result
    except (TypeError, ValueError):
        pass
    logger.warning("event=malformed_numeric field=%s value=%r default=%s", field, value, default)
    return default


def _normalize_label(value: Any) -> str:
    return "".join(character for character in str(value or "").casefold() if character.isalnum())


def _energy_band(value: float) -> str:
    if value < 0.34:
        return "low"
    if value < 0.67:
        return "moderate"
    return "high"


def _tokens(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


class _LocalSongRetriever:
    """Small in-memory TF-IDF-style index over song metadata and notes."""

    def __init__(self, songs: Sequence[Any]):
        self.documents: List[set] = []
        synthesized_count = 0
        for item in songs:
            song = _as_mapping(item)
            parts = [
                str(song.get(field, "") or "")
                for field in ("title", "artist", "genre", "mood")
            ]
            parts.extend(
                normalized
                for normalized in (
                    _normalize_label(song.get("genre")),
                    _normalize_label(song.get("mood")),
                )
                if normalized
            )
            energy = _safe_float(song.get("energy", 0.5), 0.5, "energy")
            parts.append("energy" + _energy_band(max(0.0, min(1.0, energy))))
            acousticness = _safe_float(song.get("acousticness", 0.5), 0.5, "acousticness")
            parts.append("acousticpositive" if acousticness > 0.5 else "acousticnegative")

            descriptive_fields = [
                str(value)
                for key, value in song.items()
                if key not in _SONG_FIELDS
                and value not in (None, "")
                and any(term in str(key).casefold() for term in ("description", "note", "summary", "tag"))
            ]
            if descriptive_fields:
                parts.extend(descriptive_fields)
            else:
                synthesized_count += 1
            self.documents.append(_tokens(" ".join(parts)))
        if synthesized_count:
            logger.info(
                "event=retrieval_documents_synthesized count=%d",
                synthesized_count,
            )

    def retrieve(
        self,
        query: str,
        fallback_scores: Optional[Sequence[float]] = None,
    ) -> Tuple[Dict[int, float], Dict[int, set]]:
        query_tokens = _tokens(query)
        if not query_tokens or not self.documents:
            logger.info("event=retrieval_fallback reason=empty_query_or_catalog")
            return {}, {}

        document_frequency: Dict[str, int] = {}
        for document in self.documents:
            for token in document:
                document_frequency[token] = document_frequency.get(token, 0) + 1
        weights = {
            token: math.log(1.0 + (len(self.documents) + 1) / (1 + document_frequency.get(token, 0)))
            for token in query_tokens
        }
        total_weight = sum(weights.values()) or 1.0
        scores: Dict[int, float] = {}
        matched_tokens: Dict[int, set] = {}
        for index, document in enumerate(self.documents):
            overlap = query_tokens.intersection(document)
            if overlap:
                matched_tokens[index] = overlap
                scores[index] = sum(weights[token] for token in overlap) / total_weight

        if not scores:
            fallback_index = 0
            if fallback_scores:
                fallback_index = max(range(len(fallback_scores)), key=lambda index: fallback_scores[index])
            scores[fallback_index] = 0.05
            logger.info("event=retrieval_fallback reason=no_text_overlap index=%d", fallback_index)
        else:
            top = sorted(scores.items(), key=lambda item: item[1], reverse=True)[:5]
            logger.info(
                "event=retrieval_matches count=%d matches=%s",
                len(top),
                [(index, round(score, 3)) for index, score in top],
            )
        return scores, matched_tokens


def _profile_query(user_prefs: Dict[str, Any], query: str = "") -> str:
    target = _safe_float(user_prefs.get("target_energy", 0.5), 0.5, "target_energy")
    target = max(0.0, min(1.0, target))
    return " ".join(
        (
            str(user_prefs.get("favorite_genre", "") or ""),
            str(user_prefs.get("favorite_mood", "") or ""),
            _normalize_label(user_prefs.get("favorite_genre")),
            _normalize_label(user_prefs.get("favorite_mood")),
            "energy" + _energy_band(target),
            "acousticpositive"
            if user_prefs.get("likes_acoustic") is True
            else "acousticnegative",
            str(query or ""),
        )
    )


def _explanation(
    song: Dict[str, Any],
    reasons: List[str],
    relevance: float,
    matched_tokens: set,
) -> str:
    details = [
        f"{label}={song[label]}"
        for label in ("genre", "mood")
        if song.get(label) not in (None, "")
    ]
    text_details = [
        str(value).strip()
        for key, value in song.items()
        if value not in (None, "")
        and any(term in str(key).casefold() for term in ("description", "note", "summary", "tag"))
    ]
    context = f"{song.get('title', 'Untitled')} by {song.get('artist', 'unknown artist')}"
    if details:
        context += " (" + ", ".join(details) + ")"
    if text_details:
        context += f"; catalog note: {text_details[0][:180]}"

    explanation = "; ".join(reasons) if reasons else "No exact preference matches."
    if relevance > 0 and matched_tokens:
        explanation += (
            f"; Retrieved context: {context}. "
            f"Matched query terms: {', '.join(sorted(matched_tokens))} "
            f"(retrieval relevance {relevance:.2f})"
        )
    else:
        explanation += f"; Retrieved catalog context: {context}; no direct text match"
    return explanation


def _rank_recommendations(
    user_prefs: Dict[str, Any],
    songs: Sequence[Any],
    k: Optional[int],
    query: str = "",
) -> List[Tuple[Any, float, str]]:
    if k is not None and k <= 0:
        logger.info("event=recommendations_output count=0 reason=non_positive_k")
        return []
    if not songs:
        logger.info("event=recommendations_output count=0 reason=empty_catalog")
        return []

    mapped_songs = [_as_mapping(song) for song in songs]
    base_scores = [score_song(user_prefs, song)[0] for song in mapped_songs]
    retriever = _LocalSongRetriever(songs)
    retrieval_scores, matched_tokens = retriever.retrieve(
        _profile_query(user_prefs, query),
        base_scores,
    )

    ranked: List[Tuple[Any, float, str]] = []
    for index, (item, song) in enumerate(zip(songs, mapped_songs)):
        _, reasons = score_song(user_prefs, song)
        relevance = retrieval_scores.get(index, 0.0)
        if relevance:
            reasons.append(f"Retrieval relevance (+{relevance:.2f})")
        explanation = _explanation(
            song,
            reasons,
            relevance,
            matched_tokens.get(index, set()),
        )
        ranked.append((item, base_scores[index] + relevance, explanation))
    ranked.sort(key=lambda result: result[1], reverse=True)
    selected = ranked if k is None else ranked[:k]
    titles = [_as_mapping(item).get("title", "") for item, _, _ in selected]
    logger.info("event=recommendations_output count=%d titles=%s", len(selected), titles)
    return selected


class Recommender:
    """Object-oriented interface to the same retrieval-augmented ranking flow."""

    def __init__(self, songs: List[Song]):
        self.songs = songs

    def recommend(self, user: UserProfile, k: int = 5, query: str = "") -> List[Song]:
        recommendations = _rank_recommendations(
            _as_mapping(user),
            self.songs,
            k,
            query,
        )
        return [song for song, _, _ in recommendations]

    def explain_recommendation(
        self,
        user: UserProfile,
        song: Song,
        query: str = "",
    ) -> str:
        catalog = list(self.songs)
        if not any(candidate is song for candidate in catalog):
            catalog.append(song)
        for candidate, _, explanation in _rank_recommendations(
            _as_mapping(user),
            catalog,
            None,
            query,
        ):
            if candidate is song:
                return explanation
        return "No recommendation context is available."


def load_songs(csv_path: str) -> List[Dict]:
    """Load songs from CSV, using safe numeric defaults for malformed cells."""
    songs = []
    with open(csv_path, newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames:
            logger.warning("event=songs_load_fallback reason=missing_header path=%s", csv_path)
            return songs

        for line_number, row in enumerate(reader, start=2):
            if None in row:
                logger.warning("event=songs_load_fallback reason=extra_columns line=%d", line_number)
            try:
                song_id = int(row.get("id", ""))
            except (TypeError, ValueError):
                logger.warning("event=songs_load_fallback reason=invalid_id line=%d", line_number)
                continue

            song: Dict[str, Any] = {
                key: value for key, value in row.items() if key is not None
            }
            song["id"] = song_id
            for field, default in _NUMERIC_DEFAULTS.items():
                value = row.get(field)
                try:
                    parsed = float(value)
                    if not math.isfinite(parsed):
                        raise ValueError("non-finite value")
                    song[field] = parsed
                except (TypeError, ValueError):
                    logger.warning(
                        "event=songs_load_fallback reason=invalid_numeric field=%s line=%d default=%s",
                        field,
                        line_number,
                        default,
                    )
                    song[field] = default
            for field in ("title", "artist", "genre", "mood"):
                song[field] = str(row.get(field, "") or "").strip()
            songs.append(song)

    logger.info("event=songs_loaded count=%d path=%s", len(songs), csv_path)
    return songs


def score_song(user_prefs: Dict, song: Dict) -> Tuple[float, List[str]]:
    """Score one song using the existing preference-based scoring rules."""
    score = 0.0
    reasons: List[str] = []
    genre = str(song.get("genre", "") or "")
    favorite_genre = str(user_prefs.get("favorite_genre", "") or "")
    mood = str(song.get("mood", "") or "")
    favorite_mood = str(user_prefs.get("favorite_mood", "") or "")

    if favorite_genre and _normalize_label(genre) == _normalize_label(favorite_genre):
        score += 1.0
        reasons.append("Genre match (+1.0)")
    if favorite_mood and _normalize_label(mood) == _normalize_label(favorite_mood):
        score += 1.0
        reasons.append("Mood match (+1.0)")

    target_energy = _safe_float(user_prefs.get("target_energy", 0.5), 0.5, "target_energy")
    if target_energy < 0.0 or target_energy > 1.0:
        logger.warning("event=target_energy_clamped value=%s", target_energy)
    target_energy = max(0.0, min(1.0, target_energy))
    song_energy = _safe_float(song.get("energy", 0.5), 0.5, "energy")
    song_energy = max(0.0, min(1.0, song_energy))
    energy_points = 2.0 * max(0.0, 1.0 - abs(target_energy - song_energy))
    score += energy_points
    if energy_points > 0:
        reasons.append(f"Energy proximity (+{energy_points:.2f})")

    acousticness = _safe_float(song.get("acousticness", 0.5), 0.5, "acousticness")
    if user_prefs.get("likes_acoustic") is True and acousticness > 0.5:
        score += 0.5
        reasons.append("Acoustic preference match (+0.5)")
    return score, reasons


def recommend_songs(
    user_prefs: Dict,
    songs: List[Dict],
    k: int = 5,
    query: str = "",
) -> List[Tuple[Dict, float, str]]:
    """Rank songs by preference score plus local retrieval relevance."""
    return _rank_recommendations(user_prefs, songs, k, query)
