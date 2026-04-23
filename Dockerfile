# Use official Python image
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install dependencies first (better caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Expose port
EXPOSE 8000

# Set environment variables
ENV HOST=0.0.0.0
ENV PORT=8000

# Start server
CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
