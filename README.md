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

Source: [docs/architecture.mmd](docs/architecture.mmd).

```mermaid
flowchart TD
    subgraph Inputs
        U[User preferences and optional query]
        C[songs.csv catalog]
    end

    subgraph Processing
        UI[Streamlit form or CLI]
        Q[Build profile query]
        L[load_songs and input guardrails]
        V[Validated song catalog]
        I[Local index over song attributes and description notes or tags]
        R[Retrieve matching song context]
        S[Score genre mood energy and acoustic preferences]
        F[Combine base score and retrieval relevance]
        K[Rank songs and select top k]
        E[Grounded explanation builder]
    end

    subgraph Results_and_Review
        O[Ranked recommendations with scores and evidence]
        H[Human review of relevance explanations and limitations]
    end

    G[Structured logger for loads fallbacks retrieval matches and outputs]
    T[Automated tests and edge case checks]

    U --> UI
    UI --> Q
    C --> L
    L --> V
    V --> I
    V --> S
    Q --> R
    I --> R
    Q --> S
    R --> F
    S --> F
    F --> K
    R --> E
    K --> E
    E --> O
    O --> H

    L -. logs .-> G
    R -. logs matches and fallbacks .-> G
    K -. logs ranked output .-> G
    O -. logs final output .-> G

    T -. checks malformed values and loader guardrails .-> L
    T -. checks empty catalogs and retrieval evidence .-> R
    T -. checks energy bounds and k less than or equal to zero .-> K
    T -. checks grounded explanations .-> E
```
