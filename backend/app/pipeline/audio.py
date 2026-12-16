"""Transcrição de áudio com Whisper.cpp (rodando local, CPU, PT-BR).

whisper.cpp é um binário C++ compilado no container (ver backend/Dockerfile).
Modelo padrão: small quantizado (q5) — bom PT-BR, ~500 MB, roda em CPU.

O WhatsApp envia áudio em OGG/Opus; o whisper.cpp exige WAV 16 kHz mono —
a conversão é feita com ffmpeg.
"""
import os
import subprocess
import tempfile

WHISPER_BIN = os.getenv("WHISPER_BIN", "/opt/whisper/main")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "/opt/whisper/models/ggml-small-q5_1.bin")
FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg")


def _para_wav(caminho_entrada: str) -> str:
    """Converte qualquer áudio para WAV 16 kHz mono (formato do whisper.cpp)."""
    saida = tempfile.mktemp(suffix=".wav")
    subprocess.run(
        [FFMPEG_BIN, "-y", "-i", caminho_entrada, "-ar", "16000", "-ac", "1", saida],
        check=True, capture_output=True,
    )
    return saida


def transcrever(caminho_audio: str, runner=None) -> str:
    """Transcreve áudio para texto em português.

    `runner` injetável para testes (simula o subprocesso do whisper.cpp).
    """
    runner = runner or subprocess.run
    wav = _para_wav(caminho_audio)
    try:
        r = runner(
            [WHISPER_BIN, "-m", WHISPER_MODEL, "-l", "pt", "-nt", "-f", wav],
            check=True, capture_output=True, text=True, timeout=300,
        )
        return r.stdout.strip()
    finally:
        if os.path.exists(wav):
            os.remove(wav)
