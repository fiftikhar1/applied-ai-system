"""Command-line entry point for the retrieval-augmented music recommender."""

import logging
from pathlib import Path

from src.recommender import load_songs, recommend_songs

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    songs_path = Path(__file__).resolve().parent.parent / "data" / "songs.csv"
    songs = load_songs(str(songs_path))
    profiles = {
        "High-Energy Pop": {
            "favorite_genre": "Pop",
            "favorite_mood": "Energetic",
            "target_energy": 0.9,
            "likes_acoustic": False,
            "query": "upbeat music for a workout",
        },
        "Chill Lofi": {
            "favorite_genre": "Lo-Fi",
            "favorite_mood": "Chill",
            "target_energy": 0.3,
            "likes_acoustic": True,
            "query": "calm music for studying",
        },
        "Edge Case (Conflicting)": {
            "favorite_genre": "Rock",
            "favorite_mood": "Sad",
            "target_energy": 0.9,
            "likes_acoustic": True,
            "query": "high energy but acoustic",
        },
    }

    for profile_name, user_prefs in profiles.items():
        query = user_prefs["query"]
        recommendations = recommend_songs(user_prefs, songs, k=5, query=query)
        logger.info(
            "event=profile_output profile=%s count=%d",
            profile_name,
            len(recommendations),
        )
        print(f"\nTop recommendations for {profile_name}:\n")
        for song, score, explanation in recommendations:
            print(f"{song.get('title', 'Untitled')} - Score: {score:.2f}")
            print(f"Because: {explanation}")
            print()


if __name__ == "__main__":
    main()
