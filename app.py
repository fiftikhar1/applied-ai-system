"""Streamlit interface for the retrieval-augmented music recommender."""

import logging
from pathlib import Path
from typing import Dict, List

import streamlit as st

from src.recommender import load_songs, recommend_songs

logger = logging.getLogger(__name__)
SONGS_PATH = Path(__file__).resolve().parent / "data" / "songs.csv"


@st.cache_data(show_spinner=False)
def get_songs() -> List[Dict]:
    return load_songs(str(SONGS_PATH))


st.set_page_config(page_title="Music Recommender", page_icon="🎵")
st.title("🎵 Music Recommender")
st.write(
    "Explore recommendations based on your music preferences and a local "
    "retriever that matches song attributes and catalog notes."
)

try:
    songs = get_songs()
except OSError as error:
    logger.exception("event=streamlit_catalog_error path=%s", SONGS_PATH)
    st.error(f"Could not load the song catalog at `{SONGS_PATH}`: {error}")
    st.stop()

if not songs:
    st.warning("The song catalog is empty. Add valid songs to `data/songs.csv`.")
    st.stop()

genres = sorted({song["genre"] for song in songs if song.get("genre")}, key=str.casefold)
moods = sorted({song["mood"] for song in songs if song.get("mood")}, key=str.casefold)
if not genres or not moods:
    st.error("The song catalog needs at least one non-empty genre and mood.")
    st.stop()

with st.form("recommendation_preferences"):
    st.subheader("Your preferences")
    genre_column, mood_column = st.columns(2)
    favorite_genre = genre_column.selectbox(
        "Favorite genre",
        genres,
        index=next((i for i, value in enumerate(genres) if value.casefold() == "pop"), 0),
    )
    favorite_mood = mood_column.selectbox(
        "Favorite mood",
        moods,
        index=next((i for i, value in enumerate(moods) if value.casefold() == "happy"), 0),
    )
    target_energy = st.slider(
        "Target energy",
        min_value=0.0,
        max_value=1.0,
        value=0.8,
        step=0.05,
        help="Choose a value from low energy (0) to high energy (1).",
    )
    likes_acoustic = st.checkbox("I prefer acoustic songs")
    query = st.text_input(
        "What else are you in the mood for?",
        placeholder="e.g. upbeat music for a workout or calm music for studying",
    )
    result_count = st.slider(
        "Number of recommendations",
        min_value=1,
        max_value=min(10, len(songs)),
        value=min(5, len(songs)),
    )
    submitted = st.form_submit_button("Get recommendations", type="primary")

if submitted:
    preferences = {
        "favorite_genre": favorite_genre,
        "favorite_mood": favorite_mood,
        "target_energy": target_energy,
        "likes_acoustic": likes_acoustic,
    }
    recommendations = recommend_songs(
        preferences,
        songs,
        k=result_count,
        query=query,
    )
    logger.info(
        "event=streamlit_recommendations_output count=%d genre=%s mood=%s",
        len(recommendations),
        favorite_genre,
        favorite_mood,
    )

    st.subheader("Your recommendations")
    if not recommendations:
        st.info("No recommendations are available for this catalog.")
    for rank, (song, score, explanation) in enumerate(recommendations, start=1):
        title = song.get("title") or "Untitled"
        artist = song.get("artist") or "Unknown artist"
        with st.container(border=True):
            st.markdown(f"**{rank}. {title}** — {artist}")
            st.metric("Compatibility score", f"{score:.2f}")
            with st.expander("Why this recommendation?"):
                st.write(explanation)

st.caption(f"Catalog: {len(songs)} songs · Retrieval and scoring run locally.")
