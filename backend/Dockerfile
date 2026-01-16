# NVIDIA CUDA base image for GPU support
FROM nvidia/cuda:12.2.2-cudnn8-runtime-ubuntu22.04

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    python3.10-venv \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set python3.10 as default
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.10 1 \
    && update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Install TensorFlow and DFL dependencies
RUN pip install --no-cache-dir \
    tensorflow==2.15.0 \
    tqdm \
    numexpr \
    ffmpeg-python \
    scikit-image \
    colorama

# Clone DeepFaceLab repository
RUN git clone --depth 1 https://github.com/iperov/DeepFaceLab.git /opt/DeepFaceLab

# Install DFL's requirements if they exist
RUN if [ -f /opt/DeepFaceLab/requirements.txt ]; then \
        pip install --no-cache-dir -r /opt/DeepFaceLab/requirements.txt || true; \
    fi

# Add DFL to Python path
ENV PYTHONPATH="${PYTHONPATH}:/opt/DeepFaceLab"

# Copy application code
COPY . .

# Create data directories
RUN mkdir -p /data/videos /data/faces /data/models /data/dfl_workspaces /data/dfl_exports /data/dfl_models

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
