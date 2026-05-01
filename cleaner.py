"""Claude API cleanup: filler removal, punctuation, speaker formatting, line-break optimisation."""

import os
import json
import re
from typing import List, Dict, Any

import anthropic


SYSTEM_PROMPT = """\
You are a professional subtitle editor. Given raw Whisper transcription segments \
with word-level timestamps, produce cleaned-up caption text optimised for \
readability on screen.

Rules:
1. Remove filler words (um, uh, like, you know, so, basically, actually, right).
2. Fix punctuation: capitalise sentences, add periods/commas where appropriate.
3. Normalise contractions and numbers to a readable form.
4. Never change the meaning or reorder words.
5. Keep each segment's text concise. If a segment is longer than the specified \
max_chars, split it into multiple segments, distributing timestamps proportionally \
by word count.
6. Return ONLY valid JSON — a list of segment objects with keys: \
"text", "start", "end".
7. Preserve original timestamps as closely as possible. When splitting, \
interpolate start/end times proportionally.
"""


def cleanup_segments(
    segments: List[Dict[str, Any]],
    preset: str = "social",
    max_chars: int = 42,
    api_key: str | None = None,
) -> List[Dict[str, Any]]:
    """Send segments to Claude for cleanup and return cleaned list.

    Args:
        segments: Raw Whisper output with word-level timestamps.
        preset: Label for logging / prompt context.
        max_chars: Maximum characters per caption line.
        api_key: Anthropic API key. Falls back to ANTHROPIC_API_KEY env var.

    Returns:
        Cleaned segment list with same structure.
    """
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("Set ANTHROPIC_API_KEY in environment or pass api_key.")

    client = anthropic.Anthropic(api_key=key)

    user_msg = json.dumps({
        "preset": preset,
        "max_chars": max_chars,
        "segments": segments,
    })

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    raw = response.content[0].text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

    cleaned = json.loads(raw)

    if not isinstance(cleaned, list):
        raise ValueError("Claude returned non-list JSON; cannot process.")

    return cleaned


def fallback_cleanup(
    segments: List[Dict[str, Any]],
    max_chars: int = 42,
) -> List[Dict[str, Any]]:
    """Offline fallback: basic filler removal and sentence splitting.

    Used when no Claude API key is available.
    """
    fillers = {"um", "uh", "like", "you know", "so", "basically", "actually", "right"}

    result: List[Dict[str, Any]] = []

    for seg in segments:
        words_raw = seg.get("words", [])
        if not words_raw:
            text = _clean_text(seg["text"], fillers)
            if text:
                result.append({
                    "text": text,
                    "start": seg["start"],
                    "end": seg["end"],
                })
            continue

        kept_words = [w for w in words_raw if w["word"].lower() not in fillers]
        if not kept_words:
            continue

        # Rebuild text with basic punctuation fixes
        raw_text = " ".join(w["word"] for w in kept_words)
        text = _clean_text(raw_text, set())

        # Split if too long
        chunks = _split_by_length(text, kept_words, max_chars)
        result.extend(chunks)

    return result


def _clean_text(text: str, fillers: set) -> str:
    """Capitalise first letter, add trailing period, remove extra spaces."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return ""
    text = text[0].upper() + text[1:]
    if text and text[-1] not in ".!?" :
        text += "."
    return text


def _split_by_length(
    text: str,
    words: List[Dict[str, Any]],
    max_chars: int,
) -> List[Dict[str, Any]]:
    """Split text into segments respecting max_chars, using word timestamps."""
    if len(text) <= max_chars:
        return [{"text": text, "start": words[0]["start"], "end": words[-1]["end"]}]

    segments_out: List[Dict[str, Any]] = []
    current_words: List[Dict[str, Any]] = []
    current_len = 0

    for w in words:
        added = (1 if current_words else 0) + len(w["word"])
        if current_len + added > max_chars and current_words:
            t = " ".join(x["word"] for x in current_words)
            t = _clean_text(t, set())
            segments_out.append({
                "text": t,
                "start": current_words[0]["start"],
                "end": current_words[-1]["end"],
            })
            current_words = []
            current_len = 0
        current_words.append(w)
        current_len += added

    if current_words:
        t = " ".join(x["word"] for x in current_words)
        t = _clean_text(t, set())
        segments_out.append({
            "text": t,
            "start": current_words[0]["start"],
            "end": current_words[-1]["end"],
        })

    return segments_out


if __name__ == "__main__":
    # Quick smoke test with dummy data
    dummy = [
        {"text": "so um basically like welcome to the show", "start": 0.0, "end": 2.5,
         "words": [
             {"word": "so", "start": 0.0, "end": 0.3},
             {"word": "um", "start": 0.3, "end": 0.6},
             {"word": "basically", "start": 0.6, "end": 1.0},
             {"word": "like", "start": 1.0, "end": 1.2},
             {"word": "welcome", "start": 1.2, "end": 1.6},
             {"word": "to", "start": 1.6, "end": 1.8},
             {"word": "the", "start": 1.8, "end": 2.0},
             {"word": "show", "start": 2.0, "end": 2.5},
         ]},
    ]
    out = fallback_cleanup(dummy)
    print(json.dumps(out, indent=2))
