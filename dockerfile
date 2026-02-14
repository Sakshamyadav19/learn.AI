# Use Python 3.11 slim image
FROM python:3.11-slim

# Ensure up-to-date CA certificates for MongoDB Atlas TLS (fixes SSL handshake in AWS)
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*

# Set working directory inside the container
WORKDIR /app

# Copy backend code (everything needed for API + worker)
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .

# Expose the port the API listens on
EXPOSE 8000

# Run both processes: uvicorn in background, RAG worker in foreground
# App Runner uses port 8000; ensure no trailing slash in URL config
CMD ["sh", "-c", "python -m rag.worker & exec uvicorn main:app --host 0.0.0.0 --port 8000"]
