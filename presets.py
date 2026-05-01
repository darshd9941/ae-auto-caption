"""Preset configurations: social, documentary, subtitle (SRT-compatible)."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Preset:
    """Configuration preset for caption generation."""

    name: str
    description: str

    # Whisper
    whisper_model: str = "base"
    language: Optional[str] = None

    # Cleanup
    max_chars: int = 42
    remove_fillers: bool = True

    # AE styling
    font_name: str = "ArialMT"
    font_size: int = 48
    font_color: List[float] = field(default_factory=lambda: [1, 1, 1])
    stroke_color: List[float] = field(default_factory=lambda: [0, 0, 0])
    stroke_width: int = 0
    position: str = "bottom"
    margin_bottom: int = 60
    fade_frames: int = 2

    # SRT output
    export_srt: bool = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "whisper_model": self.whisper_model,
            "language": self.language,
            "max_chars": self.max_chars,
            "font_name": self.font_name,
            "font_size": self.font_size,
            "position": self.position,
            "margin_bottom": self.margin_bottom,
            "fade_frames": self.fade_frames,
            "export_srt": self.export_srt,
        }


# ── Built-in presets ─────────────────────────────────────────────────────

SOCIAL = Preset(
    name="social",
    description=(
        "Short lines (≤38 chars) for Instagram Reels, TikTok, YouTube Shorts. "
        "Large bold font, centred bottom, fast fade."
    ),
    whisper_model="base",
    max_chars=38,
    font_size=56,
    font_color=[1, 1, 1],
    stroke_color=[0, 0, 0],
    stroke_width=3,
    position="bottom",
    margin_bottom=80,
    fade_frames=1,
)

DOCUMENTARY = Preset(
    name="documentary",
    description=(
        "Longer lines (≤65 chars) for long-form video, interviews, docs. "
        "Smaller font, less intrusive, clean white on black stroke."
    ),
    whisper_model="medium",
    max_chars=65,
    font_size=36,
    font_color=[1, 1, 1],
    stroke_color=[0, 0, 0],
    stroke_width=2,
    position="bottom",
    margin_bottom=50,
    fade_frames=2,
)

SUBTITLE = Preset(
    name="subtitle",
    description=(
        "SRT-compatible subtitles (≤42 chars per line, ≤2 lines). "
        "Exports .srt file alongside the AE script. Standard broadcast style."
    ),
    whisper_model="medium",
    max_chars=42,
    font_size=42,
    font_color=[1, 1, 1],
    stroke_color=[0, 0, 0],
    stroke_width=2,
    position="bottom",
    margin_bottom=40,
    fade_frames=0,
    export_srt=True,
)

PRESETS = {
    "social": SOCIAL,
    "documentary": DOCUMENTARY,
    "subtitle": SUBTITLE,
}


def get_preset(name: str) -> Preset:
    """Look up a preset by name (case-insensitive)."""
    key = name.lower().strip()
    if key not in PRESETS:
        available = ", ".join(PRESETS.keys())
        raise ValueError(f"Unknown preset '{name}'. Available: {available}")
    return PRESETS[key]


def list_presets() -> List[str]:
    return list(PRESETS.keys())


def export_srt(segments: list, output_path: str) -> str:
    """Write an SRT file from caption segments.

    Args:
        segments: List of dicts with text, start, end.
        output_path: Path to write the .srt file.

    Returns:
        The output path.
    """
    def _fmt_ts(seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds - int(seconds)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines: List[str] = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append(f"{_fmt_ts(seg['start'])} --> {_fmt_ts(seg['end'])}")
        lines.append(seg["text"])
        lines.append("")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return output_path


if __name__ == "__main__":
    for name, preset in PRESETS.items():
        print(f"[{name}] {preset.description}")
        print(f"  model={preset.whisper_model}  max_chars={preset.max_chars}  "
              f"font={preset.font_size}px  position={preset.position}")
