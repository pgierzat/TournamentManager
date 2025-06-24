FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y curl build-essential && apt-get clean

# Create non-root user first
RUN useradd -m appuser

# Install Poetry as non-root user
USER appuser
ENV PATH="/home/appuser/.local/bin:${PATH}"
RUN curl -sSL https://install.python-poetry.org | python3 -

# Set working directory
WORKDIR /app

# Copy only requirements first for layer caching
COPY --chown=appuser:appuser pyproject.toml poetry.lock ./

# Install dependencies
RUN poetry install --no-root

# Copy the full app
COPY --chown=appuser:appuser . .

# Install application
RUN poetry install

# Default command (can be overridden in docker-compose)
CMD ["poetry", "run", "python", "manage.py", "runserver", "0.0.0.0:8000"]