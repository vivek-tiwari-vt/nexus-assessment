# Docker & Production — Reference

Use when writing Dockerfiles or CI. See [SKILL.md](SKILL.md) for principles and checklist.

## Single-Stage Dockerfile Snippet

```dockerfile
FROM --platform=linux/arm64 python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc g++ && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
COPY main.py .
COPY data/*.csv ./data/
RUN mkdir -p outputs/forecasts outputs/metrics outputs/plots
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser
CMD ["python", "main.py"]
```

## .dockerignore Entries

```
__pycache__/
*.py[cod]
venv/ env/
.git/ .env
.vscode/ .idea/
outputs/
README.md docs/ tests/
```

## Run with Env and Volumes

```bash
docker run --rm --env-file .env \
  -v $(pwd)/data:/app/data:ro \
  -v $(pwd)/outputs:/app/outputs:rw \
  llm-forecaster
```

## GitHub Actions Build + Test

```yaml
- uses: docker/setup-buildx-action@v2
- run: docker build --platform linux/arm64 -t llm-forecaster:${{ github.sha }} .
- run: |
    docker run -e GEMINI_API_KEY=${{ secrets.GEMINI_API_KEY }} \
      llm-forecaster:${{ github.sha }} python -m pytest tests/
```
