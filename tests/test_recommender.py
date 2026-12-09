from src.recommender import (
    Recommender,
    Song,
    UserProfile,
    load_songs,
    recommend_songs,
    score_song,
)

def make_small_recommender() -> Recommender:
    songs = [
        Song(
            id=1,
            title="Test Pop Track",
            artist="Test Artist",
            genre="pop",
            mood="happy",
            energy=0.8,
            tempo_bpm=120,
            valence=0.9,
            danceability=0.8,
            acousticness=0.2,
        ),
        Song(
            id=2,
            title="Chill Lofi Loop",
            artist="Test Artist",
            genre="lofi",
            mood="chill",
            energy=0.4,
            tempo_bpm=80,
            valence=0.6,
            danceability=0.5,
            acousticness=0.9,
        ),
    ]
    return Recommender(songs)


def test_recommend_returns_songs_sorted_by_score():
    user = UserProfile(
        favorite_genre="pop",
        favorite_mood="happy",
        target_energy=0.8,
        likes_acoustic=False,
    )
    rec = make_small_recommender()
    results = rec.recommend(user, k=2)

    assert len(results) == 2
    # Starter expectation: the pop, happy, high energy song should score higher
    assert results[0].genre == "pop"
    assert results[0].mood == "happy"


def test_explain_recommendation_returns_non_empty_string():
    user = UserProfile(
        favorite_genre="pop",
        favorite_mood="happy",
        target_energy=0.8,
        likes_acoustic=False,
    )
    rec = make_small_recommender()
    song = rec.songs[0]

    explanation = rec.explain_recommendation(user, song)
    assert isinstance(explanation, str)
    assert explanation.strip() != ""


def test_query_retrieval_changes_ranking_and_explanation_uses_catalog_context():
    user = {
        "favorite_genre": "ambient",
        "favorite_mood": "calm",
        "target_energy": 0.5,
        "likes_acoustic": False,
    }
    songs = [
        {
            "id": 1,
            "title": "Ocean Drift",
            "artist": "Test Artist",
            "genre": "ambient",
            "mood": "calm",
            "energy": 0.5,
            "acousticness": 0.2,
            "description": "quiet ocean waves and drifting clouds",
        },
        {
            "id": 2,
            "title": "City Pulse",
            "artist": "Test Artist",
            "genre": "ambient",
            "mood": "calm",
            "energy": 0.5,
            "acousticness": 0.2,
            "description": "bright city lights and driving drums",
        },
    ]

    results = recommend_songs(user, songs, k=2, query="quiet ocean waves")

    assert results[0][0]["title"] == "Ocean Drift"
    assert "quiet ocean waves" in results[0][2]
    assert "Retrieved context" in results[0][2]


def test_loader_defaults_malformed_values_and_skips_invalid_ids(tmp_path):
    csv_path = tmp_path / "songs.csv"
    csv_path.write_text(
        "id,title,artist,genre,mood,energy,tempo_bpm,valence,danceability,acousticness,notes\n"
        "1,Track,Artist,pop,happy,bad,120,0.6,0.7,,bright and cheerful\n"
        "bad,Skipped,Artist,pop,happy,0.5,120,0.6,0.7,0.2,\n",
        encoding="utf-8",
    )

    songs = load_songs(str(csv_path))

    assert len(songs) == 1
    assert songs[0]["energy"] == 0.5
    assert songs[0]["acousticness"] == 0.5
    assert songs[0]["notes"] == "bright and cheerful"


def test_non_positive_k_empty_catalog_and_out_of_range_energy_are_safe():
    prefs = {
        "favorite_genre": "",
        "favorite_mood": "",
        "target_energy": 2.0,
        "likes_acoustic": False,
    }
    song = {"energy": 1.0, "acousticness": 0.0}

    assert recommend_songs(prefs, [song], k=0) == []
    assert recommend_songs(prefs, [], k=5) == []
    assert score_song(prefs, song)[0] == 2.0
    assert score_song({}, {})[0] == 2.0


def test_oop_explanation_includes_retrieved_context():
    user = UserProfile(
        favorite_genre="pop",
        favorite_mood="happy",
        target_energy=0.8,
        likes_acoustic=False,
    )
    rec = make_small_recommender()
    song = rec.songs[0]

    explanation = rec.explain_recommendation(user, song, query="bright upbeat track")

    assert "Retrieved context" in explanation
    assert "genre=pop" in explanation
