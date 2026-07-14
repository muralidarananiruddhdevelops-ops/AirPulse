FROM python:3.12-slim

WORKDIR /app

# System packages
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry

# Copy dependency files first (Docker caching)
COPY pyproject.toml poetry.lock* ./

# Install dependencies into container Python
RUN poetry config virtualenvs.create false && \
    poetry install --no-interaction --no-root

# Copy project
COPY . .

# Expose ports
EXPOSE 8080
EXPOSE 8501

ENV PYTHONUNBUFFERED=1

WORKDIR /app