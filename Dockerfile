# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies
# git is often useful for agents
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    chromium \
    chromium-driver \
    && rm -rf /var/lib/apt/lists/*

# Copy the requirements file into the container at /app
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
COPY . .

# Create logs directory if it doesn't exist to avoid permission issues if volume mounted
RUN mkdir -p logs workspace

# Make port 80 available to the world outside this container
# (Not strictly needed unless we run a server, but good practice)
# EXPOSE 80

# Define environment variable
# Use host.docker.internal to access host services (like LM Studio)
ENV LLM_base_url="http://host.docker.internal:1234/v1"

# Run main.py when the container launches
CMD ["python", "main.py"]
