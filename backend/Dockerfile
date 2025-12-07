# Use an official Python runtime as a parent image
FROM python:3.10-slim-buster

# Set the working directory in the container
WORKDIR /app/backend

# Install any needed packages specified in requirements.txt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# --- WordCell Storage Integration (Placeholder) ---
# For WordCell persistent storage, you would typically:
# 1. Ensure WordCell is configured as a volume mount in your Railway project settings.
# 2. Adjust application paths (e.g., ChromaDB path) to point to the mounted volume.
#    For example, if /mnt/wordcell is mounted, ChromaDB path would be /mnt/wordcell/chroma_data.
# 3. Install any WordCell SDKs or CLI tools if necessary (add to requirements.txt and RUN pip install).
# ----------------------------------------------------

# Expose the port FastAPI runs on
EXPOSE 8000

# Run the FastAPI application
# Using uvicorn with Gunicorn for production or just uvicorn for development
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]