# ── Stage 1: build the React frontend ────────────────────────────────────────
FROM node:22-slim AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python / Django API ─────────────────────────────────────────────
FROM python:3.13-slim

WORKDIR /app

# Install Python dependencies first (cached layer).
COPY pyproject.toml .
RUN python -c "import tomllib; d=tomllib.load(open('pyproject.toml','rb')); open('requirements.txt','w').write('\n'.join(d['project']['dependencies']))" \
    && pip install --no-cache-dir -r requirements.txt

# Copy source and install the package (no re-download of deps).
COPY . .
RUN pip install --no-cache-dir --no-deps .

# Copy the built frontend into the location Django/WhiteNoise expects.
COPY --from=frontend-builder /app/frontend/dist ./frontend_dist

# Collect static files (WhiteNoise serves them directly from STATIC_ROOT).
RUN python manage.py collectstatic --noinput

# Run migrations then start the dev server.
# The DB lives inside the container — mount a volume at /app/db.sqlite3 to persist.
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]

EXPOSE 8000
