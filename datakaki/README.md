# datakaki — data.gov.sg PoC Demo

A proof-of-concept demonstrating improvements to [data.gov.sg](https://data.gov.sg): richer metadata, join-ready datasets, interactive comparison charts, and an AI dataset assistant.

## What this demonstrates

| Gap on data.gov.sg today | PoC improvement |
|---|---|
| Sparse column titles | Plain-language column glossary with units |
| Hard to combine datasets | Standardised join keys (`date`, `station_id`, `town_slug`) |
| Download-first workflow | Interactive time-series + map comparison |
| Keyword search only | Semantic dataset suggestions (+ optional Ollama chat) |

## Curated datasets (placeholder set)

1. **Daily Rainfall by Weather Station** — NEA, Jan 2020 sample
2. **Daily Air Temperature by Weather Station** — NEA, Jan 2019 sample
3. **HDB Median Resale Prices by Town** — HDB, 3–5 room flats

Replace these by adding YAML files under `data/catalog/` and re-running the pipeline.

## Quick start (local)

```bash
cd datakaki
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Add API key (see .env.example)
cp .env.example .env   # then edit DATAGOVSG_API_KEY

# Fetch, clean, and build catalog
python scripts/run_pipeline.py

# Run the Dash app
python app/main.py
```

Open http://localhost:8050

## AI assistant (optional)

1. Install [Ollama](https://ollama.com) and pull a small model: `ollama pull qwen2.5:3b`
2. Set in `.env`: `ENABLE_AI=true`
3. Use the chat sidebar in the app

Without Ollama, the assistant falls back to semantic search over the dataset catalog.

## Deploy to Render

1. Push this repo to GitHub
2. Create a **Web Service** on [Render](https://render.com)
3. Connect the repo; Render detects the `Dockerfile`
4. Set env vars: `ENABLE_AI=false`, `PORT=8050`
5. Deploy — curated Parquet is bundled, no API key needed at runtime

See [`render.yaml`](render.yaml) for a blueprint.

## Project structure

```
app/           Dash visualiser
scripts/       Fetch + clean pipeline
data/catalog/  Enhanced metadata (YAML)
data/curated/  Join-ready Parquet (committed for demo)
ai/            RAG catalog search + Ollama assistant
```

## PM demo script

1. Show dataset list with improved descriptions
2. Select rainfall + temperature → overlay time series
3. Show geo map with station/town markers
4. Toggle metadata panel: improved vs original API fields
5. Ask the assistant: *"Compare rainfall and temperature trends"*

## API key

Used only by local curation scripts (`scripts/fetch_dataset.py`), never by the hosted app. Register at https://data.gov.sg/signin
