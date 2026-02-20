FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers (if needed)
RUN python -m playwright install chromium || true

# Copy application code
COPY . .

# Create data directories
RUN mkdir -p data/raw data/processed data/chunks data/chroma_db

# Expose port
EXPOSE 8000

# Run API by default
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
