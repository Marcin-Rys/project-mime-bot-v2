FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy bot code
COPY bot ./bot
COPY db ./db

# Expose webhook port
EXPOSE 8001

RUN chmod +x /app/db/db_start.sh
CMD ["sh", "/app/db/db_start.sh"]