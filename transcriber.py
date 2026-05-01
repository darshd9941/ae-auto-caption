"""Whisper transcription of After Effects composition audio."""

import whisper
import numpy as np
import tempfile
import os
from typing import List, Dict, Any


def transcribe_audio(
    audio_path: str,
    model_size: str = "base",
    language: str | None = None,
) -> List[Dict[str, Any]]:
    """Transcribe audio file using Whisper and return word-level segments.

    Args:
        audio_path: Path to the audio file (WAV, MP3, etc.).
        model_size: Whisper model size — tiny, base, small, medium, large.
        language: ISO 639-1 language code (e.g. 'en'). None = auto-detect.

    Returns:
        List of segment dicts with keys:
            text, start, end, words[{word, start, end}, ...]
    """
    model = whisper.load_model(model_size)
    result = model.transcribe(
        audio_path,
        language=language,
        word_timestamps=True,
        verbose=False,
    )

    segments: List[Dict[str, Any]] = []
    for seg in result["segments"]:
        words = []
        for w in seg.get("words", []):
            words.append({
                "word": w["word"].strip(),
                "start": round(w["start"], 3),
                "end": round(w["end"], 3),
            })
        segments.append({
            "text": seg["text"].strip(),
            "start": round(seg["start"], 3),
            "end": round(seg["end"], 3),
            "words": words,
        })

    return segments


def extract_audio_from_aep(aep_path: str) -> str:
    """Stub: extract audio from an After Effects project.

    In production this would call aerender or ffmpeg to dump the comp audio.
    For now it expects a pre-exported WAV/MP3 next to the .aep file.
    """
    base = os.path.splitext(aep_path)[0]
    for ext in (".wav", ".mp3", ".aac", ".flac"):
        candidate = base + ext
        if os.path.isfile(candidate):
            return candidate
    raise FileNotFoundError(
        f"No audio file found next to {aep_path}. "
        "Export the comp audio first (File > Export > Add to Render Queue)."
    )


if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python transcriber.py <audio_file> [model_size]")
        sys.exit(1)

    path = sys.argv[1]
    size = sys.argv[2] if len(sys.argv) > 2 else "base"
    segs = transcribe_audio(path, model_size=size)
    print(json.dumps(segs, indent=2))
