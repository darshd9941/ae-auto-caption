"""Streamlit web app for the Auto-Caption pipeline."""

import os
import json
import tempfile
import streamlit as st

from transcriber import transcribe_audio
from cleaner import cleanup_segments, fallback_cleanup
from ae_insert import generate_extend_script, write_extend_script
from presets import get_preset, list_presets, export_srt, PRESETS


def main():
    st.set_page_config(page_title="Auto-Caption", page_icon="🎬", layout="wide")
    st.title("🎬 Auto-Caption with AI Cleanup")
    st.caption("Whisper transcription → Claude cleanup → styled After Effects text layers")

    # ── Sidebar ──────────────────────────────────────────────────────
    with st.sidebar:
        st.header("Settings")

        preset_name = st.selectbox("Preset", list_presets(), index=0)
        preset = get_preset(preset_name)
        st.info(preset.description)

        api_key = st.text_input(
            "Anthropic API Key",
            type="password",
            help="Leave blank to use ANTHROPIC_API_KEY env var or offline fallback.",
        )

        whisper_model = st.selectbox(
            "Whisper model",
            ["tiny", "base", "small", "medium", "large"],
            index=1,
            help="Larger = slower but more accurate.",
        )

        language = st.text_input(
            "Language (ISO 639-1)",
            value="",
            placeholder="auto",
            help="e.g. 'en', 'es', 'fr'. Blank = auto-detect.",
        )

        st.divider()
        st.subheader("AE Text Style")
        font_size = st.slider("Font size", 20, 120, preset.font_size)
        position = st.selectbox("Position", ["top", "centre", "bottom"], index=2)
        margin = st.slider("Margin (px)", 10, 200, preset.margin_bottom)
        fade = st.slider("Fade frames", 0, 10, preset.fade_frames)

    # ── Main area ────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        "Upload audio file",
        type=["wav", "mp3", "aac", "flac", "m4a", "ogg"],
    )

    if uploaded is not None:
        # Save to temp file
        suffix = os.path.splitext(uploaded.name)[1]
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(uploaded.read())
        tmp.close()

        st.audio(uploaded, format=f"audio/{suffix.lstrip('.')}")

        if st.button("▶  Run Pipeline", type="primary"):
            run_pipeline(
                audio_path=tmp.name,
                whisper_model=whisper_model,
                language=language or None,
                api_key=api_key or None,
                preset=preset,
                font_size=font_size,
                position=position,
                margin=margin,
                fade=fade,
            )

    # ── Paste raw segments ───────────────────────────────────────────
    with st.expander("Or paste raw Whisper JSON segments"):
        raw_json = st.text_area("JSON array of segments", height=200)
        if st.button("Clean & Generate"):
            try:
                segments = json.loads(raw_json)
                run_cleanup_only(
                    segments=segments,
                    api_key=api_key or None,
                    preset=preset,
                    font_size=font_size,
                    position=position,
                    margin=margin,
                    fade=fade,
                )
            except json.JSONDecodeError:
                st.error("Invalid JSON.")


def run_pipeline(
    audio_path: str,
    whisper_model: str,
    language: str | None,
    api_key: str | None,
    preset,
    font_size: int,
    position: str,
    margin: int,
    fade: int,
):
    """Execute the full pipeline with progress updates."""
    status = st.status("Running pipeline…", expanded=True)

    # Step 1 — Transcribe
    status.write("🎙️ Transcribing with Whisper…")
    try:
        segments = transcribe_audio(audio_path, model_size=whisper_model, language=language)
    except Exception as e:
        status.update(label="Transcription failed", state="error")
        st.error(f"Whisper error: {e}")
        return
    status.write(f"✅ Got {len(segments)} raw segments")

    # Step 2 — Clean
    status.write("🧹 Cleaning with Claude…")
    try:
        cleaned = cleanup_segments(
            segments,
            preset=preset.name,
            max_chars=preset.max_chars,
            api_key=api_key,
        )
        used_claude = True
    except Exception:
        status.write("⚠️ Claude unavailable — using offline fallback")
        cleaned = fallback_cleanup(segments, max_chars=preset.max_chars)
        used_claude = False
    status.write(f"✅ {len(cleaned)} cleaned segments")

    # Show cleaned text
    display_segments(cleaned, used_claude)

    # Step 3 — Generate ExtendScript
    status.write("🎬 Generating ExtendScript…")
    jsx_path = os.path.join(tempfile.gettempdir(), "auto_caption_output.jsx")
    write_extend_script(
        cleaned,
        jsx_path,
        font_name=preset.font_name,
        font_size=font_size,
        font_color=preset.font_color,
        stroke_color=preset.stroke_color,
        stroke_width=preset.stroke_width,
        position=position,
        margin_bottom=margin,
        fade_frames=fade,
    )
    status.write(f"✅ Script saved to `{jsx_path}`")
    status.update(label="Pipeline complete", state="complete")

    # Download buttons
    col1, col2 = st.columns(2)
    with col1:
        with open(jsx_path, "r", encoding="utf-8") as f:
            st.download_button("⬇  Download .jsx", f.read(), file_name="auto_caption.jsx")
    with col2:
        if preset.export_srt:
            srt_path = os.path.join(tempfile.gettempdir(), "auto_caption.srt")
            export_srt(cleaned, srt_path)
            with open(srt_path, "r", encoding="utf-8") as f:
                st.download_button("⬇  Download .srt", f.read(), file_name="auto_caption.srt")

    # Raw JSON
    with st.expander("Raw cleaned JSON"):
        st.json(cleaned)


def run_cleanup_only(
    segments,
    api_key: str | None,
    preset,
    font_size: int,
    position: str,
    margin: int,
    fade: int,
):
    """Run cleanup + ExtendScript generation on pasted segments."""
    status = st.status("Cleaning…", expanded=True)
    try:
        cleaned = cleanup_segments(
            segments, preset=preset.name, max_chars=preset.max_chars, api_key=api_key,
        )
        used_claude = True
    except Exception:
        cleaned = fallback_cleanup(segments, max_chars=preset.max_chars)
        used_claude = False

    display_segments(cleaned, used_claude)

    jsx_path = os.path.join(tempfile.gettempdir(), "auto_caption_output.jsx")
    write_extend_script(
        cleaned, jsx_path,
        font_name=preset.font_name, font_size=font_size,
        font_color=preset.font_color, stroke_color=preset.stroke_color,
        stroke_width=preset.stroke_width, position=position,
        margin_bottom=margin, fade_frames=fade,
    )
    status.update(label="Done", state="complete")

    with open(jsx_path, "r", encoding="utf-8") as f:
        st.download_button("⬇  Download .jsx", f.read(), file_name="auto_caption.jsx")


def display_segments(segments, used_claude: bool):
    """Render a table of cleaned segments."""
    st.subheader("Cleaned Segments")
    for i, seg in enumerate(segments):
        cols = st.columns([1, 2, 6])
        cols[0].markdown(f"**{i+1}**")
        cols[1].code(f"{seg['start']:.2f} → {seg['end']:.2f}")
        cols[2].markdown(seg["text"])
    method = "Claude" if used_claude else "Offline fallback"
    st.caption(f"Cleanup method: {method}")


if __name__ == "__main__":
    main()
