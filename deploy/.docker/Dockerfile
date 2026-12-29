
FROM python:3.12-slim

# --------------------------------------------------
# Environment
# --------------------------------------------------
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PYTHONPATH=/app \
    SELLBIRD_HOME=/srv/sellbird

WORKDIR /app

# --------------------------------------------------
# System dependencies
# --------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    libatomic1 \
    && rm -rf /var/lib/apt/lists/*

# --------------------------------------------------
# Python dependencies and Playwright
# --------------------------------------------------
COPY app/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/* /root/.cache

# --------------------------------------------------
# Create non-root application user
# --------------------------------------------------
ARG SELLBIRD_UID=1000
ARG SELLBIRD_GID=1000

RUN test "$SELLBIRD_UID" -gt 0 \
    && test "$SELLBIRD_GID" -gt 0 \
    && groupadd --gid "$SELLBIRD_GID" sellbird \
    && useradd \
    --create-home \
    --uid "$SELLBIRD_UID" \
    --gid "$SELLBIRD_GID" \
    sellbird

# --------------------------------------------------
# Copy application
# --------------------------------------------------
COPY app/sellbird/ ./sellbird/
COPY app/prompts/ ./prompts/
COPY app/skills/ ./skills/
COPY app/sellbird.yaml ./sellbird.yaml
# Marks /app as the source of the shipped defaults (sellbird.paths.is_checkout).
COPY app/pyproject.toml ./pyproject.toml

# --------------------------------------------------
# Application directories and permissions
# --------------------------------------------------
# /srv/sellbird is the persistent home (settings, skills, prompts); its volume
# takes this folder's owner when it is first created.
RUN mkdir -p /srv/sellbird/data \
    && chmod 700 /srv/sellbird \
    && chown -R sellbird:sellbird /app /srv/sellbird /ms-playwright

# --------------------------------------------------
# Runtime user
# --------------------------------------------------
USER sellbird

ENV PATH="/home/sellbird/.local/bin:${PATH}"

# --------------------------------------------------
# Install Claude CLI
# --------------------------------------------------
RUN installer="$(mktemp)" \
    && curl -fsSL https://claude.ai/install.sh -o "$installer" \
    && bash "$installer" \
    && rm "$installer" \
    && python -c "from sellbird.claude_runtime import check_cli; print(check_cli())"

# --------------------------------------------------
# Container entrypoint (reverse-proxy support)
# --------------------------------------------------
COPY --chown=sellbird:sellbird .docker/entrypoint.py ./entrypoint.py

# --------------------------------------------------
# Health check
# --------------------------------------------------
HEALTHCHECK --interval=1m \
    --timeout=10s \
    --start-period=1m \
    --retries=3 \
    CMD python -c "import socket; socket.create_connection(('127.0.0.1', 5555), timeout=5).close()"

# --------------------------------------------------
# Startup
# --------------------------------------------------
ENTRYPOINT ["python", "/app/entrypoint.py"]

CMD ["dashboard"]
