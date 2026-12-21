FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN useradd --create-home --shell /bin/bash appuser
WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY skills ./skills

RUN pip install --no-cache-dir ".[gateway]"

USER appuser
EXPOSE 8080

CMD ["uvicorn", "sovereign_ai_kit.gateway:create_fastapi_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
