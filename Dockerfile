FROM python:3.13-slim

WORKDIR /app

# Install dependencies first (cached layer).
COPY pyproject.toml .
RUN python -c "import tomllib; d=tomllib.load(open('pyproject.toml','rb')); open('requirements.txt','w').write('\n'.join(d['project']['dependencies']))" \
    && pip install --no-cache-dir -r requirements.txt

# Copy source and install the package.
COPY . .
RUN pip install --no-cache-dir --no-deps .

EXPOSE 8000

CMD ["uvicorn", "ledger_fastapi.main:app", "--host", "0.0.0.0", "--port", "8000"]
