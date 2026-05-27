# Deploy to Render

## Prerequisites

- GitHub repo pushed with this project (set **Root Directory** to `datakaki` if the repo contains a parent folder)
- [Render](https://render.com) account (free tier)

## Steps

1. **Push to GitHub**

```bash
cd /path/to/repo
git add datakaki/
git commit -m "Add data.gov.sg PoC demo"
git push origin main
```

2. **Create Web Service on Render**

- New → Web Service → Connect repository
- **Root Directory:** `datakaki` (if nested) or `.` (if repo root is this project)
- **Runtime:** Docker
- **Instance type:** Free

3. **Environment variables**

| Key | Value |
|---|---|
| `ENABLE_AI` | `false` |
| `USE_KEYWORD_SEARCH` | `true` |
| `PORT` | `8050` |

4. **Deploy**

Render reads [`render.yaml`](render.yaml) or the [`Dockerfile`](Dockerfile) automatically.

5. **Verify**

Open the Render URL (e.g. `https://datakaki-poc.onrender.com`). Cold start on free tier may take 30–60 seconds.

## Local production test

```bash
cd datakaki
source .venv/bin/activate
export USE_KEYWORD_SEARCH=true ENABLE_AI=false
gunicorn app.main:server --bind 0.0.0.0:8050
```

## Optional: AI on local demo

```bash
ollama pull qwen2.5:3b
export ENABLE_AI=true
pip install -r requirements.txt   # includes sentence-transformers
python app/main.py
```
