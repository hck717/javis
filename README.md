# Javis - Local Voice Assistant

A private, local-only Jarvis-style assistant for macOS with voice input/output, memory, and Cantonese support.

## Stack

- `Ollama` + `qwen2.5:7b` (or any local Ollama model)
- FastAPI orchestrator
- PostgreSQL memory store (via Docker)
- `faster-whisper` STT for local transcription
- macOS `say` command for TTS voice output

## Quick Start

```bash
# 1. Clone or extract this repo
# 2. Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -e ".[speech]"

# 4. Start PostgreSQL
docker compose up -d postgres

# 5. Run the GUI
python -m app.gui
```

Then open http://127.0.0.1:8001 in your browser.

## Language Support

- **English** - select "English" from the language dropdown
- **Cantonese / 粵語** - select "粵語 / Cantonese" from the language dropdown

## Voice Features

- Press `Cmd + Shift + R` (or `Ctrl + Shift + R`) to toggle voice recording
- Voice replies are spoken using macOS voices (`Sinji` for Cantonese)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `qwen2.5:7b` | Model to use |
| `DATABASE_URL` | PostgreSQL connection string | |
| `JAVIS_MAC_VOICE` | `Sinji` | Cantonese TTS voice |
| `JAVIS_MAC_VOICE_EN` | `Eddy (English (US))` | English TTS voice |

## API Endpoints

- `GET /health` - health check
- `POST /chat` - text chat
- `POST /voice/respond` - voice chat (upload audio file)
- `POST /speak` - speak text aloud
- `GET /memory/search` - search conversation history

## License

MIT