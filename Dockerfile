FROM python:3.12-slim

WORKDIR /app

# Install uv and system deps for PyMuPDF
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmupdf-dev curl \
    && rm -rf /var/lib/apt/lists/* \
    && curl -Ls https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

COPY pyproject.toml .
RUN uv sync --no-dev

COPY . .

# Reflex requires an init before first run
RUN uv run reflex init

EXPOSE 8080

CMD ["uv", "run", "reflex", "run", "--env", "prod", "--backend-port", "8080"]
