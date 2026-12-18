# Classic Snake

A classic Snake game in a single HTML file (`index.html`), packaged as a Docker container served by Nginx on port 80 with persistent high-score storage in `/storage`.

## Features

- Single-file HTML/CSS/JS Snake game (`index.html`) with Arrow/WASD, touch swipe, and mobile D-pad controls
- Nginx serving HTTP on port `80`
- Healthcheck endpoint at `GET /up` returning `200 OK` with `success`
- Persistent high score & top-10 leaderboard stored in `/storage/scores.json` via `/api/scores` (with automatic `localStorage` fallback if opened directly as a file)

## Quick Start

Pull the prebuilt image from GitHub Container Registry:

```bash
docker run -d --name snake -p 80:80 -v snake-storage:/storage ghcr.io/trnrhx/snake:latest
```

Or build locally:

```bash
docker build -t snake .
docker run -d --name snake -p 80:80 -v snake-storage:/storage snake
```

Or with Docker Compose:

```bash
docker compose up -d --build
```

## Endpoints

- `GET /` — Classic Snake game
- `GET /up` — Healthcheck (`200 OK`, body: `success`)
- `GET /api/scores` — Fetch persistent high score and leaderboard from `/storage/scores.json`
- `POST /api/scores` — Submit a score (`{"name": "PLAYER", "score": 12}`)
