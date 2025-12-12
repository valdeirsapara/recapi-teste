FROM python:3.13-slim

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    netcat-traditional \
    python3-dev \
    gcc \
    musl-dev \
    libreadline-dev \ 
    ffmpeg \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*



RUN mkdir -p /app/src/requirements/
RUN pip install --upgrade pip 
ADD requirements/ /app/src/requirements/
    
ARG requirements=production

RUN pip install -r /app/src/requirements/$requirements.txt --no-cache-dir
