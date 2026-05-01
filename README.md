# Auto-Caption with AI Cleanup

Auto-caption After Effects compositions — Whisper transcription, Claude cleanup, styled text layers with hold keyframes.

## The Problem

Manually timing and styling captions for After Effects is tedious and error-prone. Whisper gives you raw transcription, but the output is full of filler words, inconsistent punctuation, and poorly timed lines.

## The Solution

This pipeline chains three steps:

1. **Whisper Transcription** — Extracts word-level timestamps from comp audio
2. **Claude AI Cleanup** — Removes filler words, fixes punctuation, optimises line breaks for screen readability, and splits long segments proportionally
3. **ExtendScript Generation** — Creates a `.jsx` file that inserts properly timed, styled text layers with hold keyframes into your AE comp

## Installation

```bash
git clone https://github.com/darshd9941/ae-auto-caption.git
cd ae-auto-caption
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your Anthropic API key
```

## Usage

### Web app (Streamlit)

```bash
streamlit run app.py
```

Open the local URL, upload an audio file, pick a preset, and download the generated `.jsx` script.

### CLI

```bash
# Transcribe
python transcriber.py audio.wav > segments.json

# Clean (requires ANTHROPIC_API_KEY)
python cleaner.py  # or import and call cleanup_segments()

# Generate ExtendScript
python ae_insert.py
```

### In After Effects

1. Export your comp audio: **File → Export → Add to Render Queue** → output as WAV
2. Run the pipeline (web app or CLI)
3. In AE: **File → Scripts → Run Script File** → select the `.jsx`
4. Caption layers appear with hold keyframes — adjust positions as needed

## Presets

| Preset | Max chars | Font size | Use case |
|--------|-----------|-----------|----------|
| **social** | 38 | 56px | Instagram Reels, TikTok, YouTube Shorts — short punchy lines |
| **documentary** | 65 | 36px | Long-form video, interviews, documentaries — unobtrusive |
| **subtitle** | 42 | 42px | SRT-compatible broadcast subtitles — exports `.srt` file |

## Project Structure

```
ae-auto-caption/
├── transcriber.py   # Whisper transcription with word-level timestamps
├── cleaner.py       # Claude API cleanup + offline fallback
├── ae_insert.py     # ExtendScript generator for AE text layers
├── presets.py       # Preset configs (social, documentary, subtitle)
├── app.py           # Streamlit web interface
├── requirements.txt
├── .env.example
└── README.md
```

## How It Works

### Transcriber
Loads a Whisper model (`base` by default) and runs `word_timestamps=True` to get per-word timing. This precision is critical for syncing captions to speech.

### Cleaner
Sends segments to Claude (`claude-sonnet-4-20250514`) with a system prompt that enforces subtitle editing rules: filler removal, punctuation normalisation, and proportional splitting when lines exceed the preset's character limit. An offline fallback handles cases without an API key.

### ExtendScript
Generates a self-contained `.jsx` that:
- Finds the active (or named) comp
- Creates a text layer per segment
- Applies font, colour, stroke, and justification
- Sets opacity hold keyframes at segment boundaries
- Optionally adds background solid layers

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | No* | Anthropic API key for Claude cleanup. Without it the offline fallback runs. |

## License

MIT — see [LICENSE](LICENSE).

## Author

darshd9941
