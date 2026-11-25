FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml ./
COPY video_qc_mcp ./video_qc_mcp
RUN pip install --no-cache-dir .

ENTRYPOINT ["video-qc-mcp"]
