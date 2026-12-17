FROM python:3.12-slim

# ffmpeg (conversão de áudio) + toolchain para compilar o whisper.cpp
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg git build-essential cmake \
    && rm -rf /var/lib/apt/lists/*

# whisper.cpp: compila o binário e baixa o modelo small quantizado (PT-BR em CPU)
RUN git clone --depth 1 https://github.com/ggml-org/whisper.cpp /opt/whisper \
    && cd /opt/whisper && cmake -B build && cmake --build build -j --config Release \
    && cp build/bin/whisper-cli /opt/whisper/main \
    && bash models/download-ggml-model.sh small-q5_1 \
    && rm -rf build .git

WORKDIR /code
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY prompts/ /prompts/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
