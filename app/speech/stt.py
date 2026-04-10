from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import logging
import os
import tempfile


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel

    model_name = os.environ.get("JAVIS_WHISPER_MODEL", "small")
    return WhisperModel(model_name, device="cpu", compute_type="int8")


def transcribe_audio_file(path: str | Path, language: str | None = None) -> str:
    model = _model()
    language = language or os.environ.get("JAVIS_WHISPER_LANGUAGE", "").strip() or None
    segments, _info = model.transcribe(str(path), language=language)
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return text or ""


def transcribe_audio_bytes(audio: bytes, suffix: str = ".wav", language: str | None = None) -> str:
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
        temp_file.write(audio)
        temp_file.flush()
        temp_path = temp_file.name

    try:
        return transcribe_audio_file(temp_path, language=language)
    finally:
        try:
            Path(temp_path).unlink(missing_ok=True)
        except Exception as e:
            logging.warning("Failed to clean temp audio file: %s", e)
