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


## Music Recommender RAG Simulation

## Original Project & Baseline Summary
This project branches off Music Recommender Simulation. That earlier project loaded song tracks from data/songs.csv and scored them against user preferences (favorite_genre, favorite_mood, target_energy, and likes_acoustic) using exact label matches, linear energy proximity, and an acousticness cutoff. It ranked songs by score and generated rule-based explanations listing which preference criteria matched.

## Title and Summary
The titel is applied-ai-systems, obviously going off of my previous project. It upgrades the baseline recommender using RAG, structured logging, and defensive guardrails. Rather than relying solely on exact metadata matches or tacking on an external summary, the system retrieves relevant song context/notes for a user profile or query, uses that retrieved evidence to influence ranking and explanations, and logs pipeline decisions and edge cases. This matters because music discovery often depends on nuanced vibe, mood, and context cues that rigid rule weights miss, while still keeping recommendations grounded in real catalog data.

## Architecture Overview
The system is organized into four connected parts (see the system diagram for the full flow):
Inputs & Catalog: Accepts user preference profiles/queries (favorite_genre, favorite_mood, target_energy, likes_acoustic, and optional vibe/context text) alongside data/songs.csv.
Core Pipeline: load_songs loads catalog rows with input guardrails and safe defaults. a local retriever matches user preferences/queries against song metadata and context text; the scoring/ranking logic (score_song, recommend_songs, and Recommender) blends preference matching with retrieved song context to produce ranked top picks and grounded explanations; and a structured logger records retrievals, fallbacks, and errors.
Outputs:Returns top recommended songs, scores, grounded explanations, and log entries.
Testing & Human Oversight: Automated tests check normal profiles, conflicting edge cases, boundary values, and repeatability across runs, while human review inspects rankings, explanations, and logs.

## Setup Instructions
To set up and run the project locally, first clone the repository and navigate into the project directory in your terminal. Create and activate a virtual environment (python -m venv .venv, followed by source .venv/bin/activate on macOS/Linux or .venv\Scripts\Activate.ps1 on Windows PowerShell), then install any required packages listed in requirements.txt using pip install -r requirements.txt. Once dependencies are in place and data/songs.csv is present in the expected path, run python main.py from the project root to execute the sample profiles and print recommendations, explanations, and logs (or run your Streamlit entry script if launching the web interface).

## Sample Interactions
For the HighEnergy Pop profile, the system retrieves matching pop and high energy song context and ranks upbeat tracks with energy near 0.9 at the top, pairing score breakdowns with grounded context notes explaining why each track fits.

## Design Decisions

I built the RAG retrieval layer directly inside the recommendation pipeline rather than as a standalone script so that retrieved song context actively shapes candidate ranking and explanations while preserving existing interfaces like load_songs, score_song, recommend_songs, Song, UserProfile, and Recommender. I chose a lightweight local retrieval approach over external hosted APIs or heavy vector databases so anyone can run the project reproducibly without external API keys or network dependencies. The main trade-off is that local lexical/attribute retrieval has less semantic nuance than large neural embeddings, which I addressed by indexing song attributes alongside descriptive text/context and adding guardrails and logging for sparse or missing fields.

## Testing Summary
Testing confirmed that the recommender produces sensible rankings across standard profile stays deterministic across repeated runs, and handles boundary and malformed inputs safely through guardrails and logs. Where the system had more nuance was on conflicting profiles like Edge Case (Conflicting) or tracks with sparse descriptive notes, where competing attributes or limited text can lead to close scores and fallback behavior.  My testing showed that grounding explanations in retrieved evidence makes outputs easier to verify, while explicit guardrails and logs are essential for diagnosing edge cases cleanly.

## Reflection
Working on this project taught me how much reliability depends on wiring new AI capabilities into the main control flow, validating edge cases early, and keeping logs clear enough to trace why a result occurred. Breaking changes down incrementally and checking how retrieved context actually affects outputs made debugging far more structured and dependable.