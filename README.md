# Retrieval-Augmented Music Recommender

A small, local music recommender that combines user preference scoring with
TF-IDF-style retrieval over song metadata. The retriever uses description,
notes, summary, or tags columns when available; otherwise it builds context
from each song's existing attributes. Recommendation explanations cite the
matched song attributes and catalog text.

## Setup and run

From the project root, create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the project's dependencies and launch the Streamlit app:

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

The app loads `data/songs.csv` relative to the project. To run the original
CLI example instead, use `python -m src.main`. Run tests with
`python -m pytest -q`.

## Deploy on Streamlit Community Cloud

1. Select the public repository `fiftikhar1/applied-ai-system` in Community
   Cloud.
2. Choose the `main` branch and set the app file path to `app.py`.
3. Deploy. The dependencies are listed in `requirements.txt`; no secrets or
   external services are required.

The backwards-compatible `recommend_songs(user_prefs, songs, k=5)` function
and `Recommender` class accept an optional `query` string for additional
retrieval context. CSV description/notes columns are optional.

## Architecture

See the Mermaid source in [diagrams/architecture.mmd](diagrams/architecture.mmd).
Architecture image exports belong in [assets](assets/).
