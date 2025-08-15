# --- Stage 1: Builder ---
# Use the official uv image which has Python and uv pre-installed.
FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim AS builder

# Install system dependencies (FFmpeg)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app

# Create a virtual environment that we can copy to the final stage
RUN uv venv

# Copy only the dependency files to leverage Docker layer caching
COPY requirements.txt pyproject.toml uv.lock ./

# Install dependencies into the virtual environment using the lock file.
# The --compile-bytecode flag can improve startup time in production.
RUN uv sync --locked --compile-bytecode

# Copy the rest of the application source code
COPY . .

# --- Stage 2: Final Production Image ---
# Start from a clean, slim Python image. It doesn't need uv itself.
FROM python:3.11-slim

# Install FFmpeg, as it's a runtime dependency
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# Set the working directory
WORKDIR /app

# Copy the virtual environment (with all dependencies) from the builder stage
COPY --from=builder /app/.venv ./.venv

# Copy the application code from the builder stage
COPY --from=builder /app .

# Activate the virtual environment by adding its bin to the PATH
ENV PATH="/app/.venv/bin:$PATH"

# Expose the port the app runs on
EXPOSE 5000

# The command to run the app using the waitress production server
# This command is now simpler because the venv is on the PATH
CMD ["waitress-serve", "--host=0.0.0.0", "--port=5000", "app:app"]