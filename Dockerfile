FROM python:3.11-slim

WORKDIR /app

# Bitbucket API token for accessing private repos
ARG CN_API_TOKEN
ENV CN_API_TOKEN=$CN_API_TOKEN

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    gcc \
    git \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY app/ ./app/
COPY tests/ ./tests/
COPY environments/ ./environments/
COPY scripts/ ./scripts/

# Copy configuration files for code quality tools
COPY pyproject.toml .
COPY .flake8 .

# Set Python path to include the app directory
ENV PYTHONPATH=/app

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash app && chown -R app:app /app
USER app

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
