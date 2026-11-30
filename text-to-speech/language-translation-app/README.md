# Language Translation App (Langly)

Translate text between 40+ languages and hear results spoken aloud. Type or speak input, get instant translation with Lightning TTS and Pulse STT.

## Features

- **Type or speak** — Enter text or use the mic to speak (Pulse STT)
- **40+ source languages** — Chinese, Japanese, Korean, Spanish, French, and many more
- **15 target languages** — A subset of Lightning v3.1 Pro's 31-language catalog. Translate and hear results with Pro TTS
- **Voice selector** — Choose from language-specific TTS voices
- **Copy & download** — Copy text or save audio as WAV
- **History** — Last 10 translations

## Requirements

> Base dependencies are installed via the root [`requirements.txt`](../../requirements.txt). See the [main README](../../README.md#usage) for setup. Add `SMALLEST_API_KEY` to your `.env`.

Extra dependencies:

```bash
cd text-to-speech/language-translation-app
uv pip install -r requirements.txt
```

## Usage

### 1. Backend

```bash
cd text-to-speech/language-translation-app
cp .env.sample .env
# Add your SMALLEST_API_KEY to .env

uv run uvicorn app.main:app --reload --port 8000 --app-dir backend
```

### 2. Frontend

In a separate terminal:

```bash
cd text-to-speech/language-translation-app/frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

## Recommended Usage

- Learning pronunciation of translated phrases in your target language
- Quick translation with audio feedback for language learners
- For real-time streaming transcription, see [Realtime Microphone](../../speech-to-text/websocket/realtime-microphone-transcription/)

## Structure

```
language-translation-app/
├── .env.sample
├── requirements.txt
├── README.md
├── backend/
│   └── app/
│       ├── main.py      # FastAPI routes: translate, TTS, STT, voices
│       ├── config.py    # Language config
│       ├── tts.py       # Lightning TTS (unified /waves/v1/tts endpoint)
│       ├── stt.py       # Pulse STT
│       ├── translator.py # Google Translate via deep-translator
│       └── database.py  # SQLite history
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx      # React UI: translate, speak, mic, voice selector
        ├── App.css
        └── main.jsx
```

## How It Works

1. **Translation** — Text is sent to the backend, translated via Google (deep-translator, free), and returned.
2. **TTS** — Lightning v3.1 Pro via the unified `/waves/v1/tts` endpoint for all target languages. Voices are filtered by language tag from `GET /waves/v1/lightning-v3.1-pro/get_voices`.
3. **STT** — Pulse STT transcribes mic input; only languages supported by both Pulse and Lightning are enabled for speech input.

## API Reference

- [Lightning TTS](https://docs.smallest.ai/models/text-to-speech/overview)
- [Pulse STT](https://docs.smallest.ai/models/speech-to-text/overview)

## Next Steps

- [Jarvis Voice Assistant](../../speech-to-text/websocket/jarvis/) — Always-on assistant with wake word, LLM, and TTS
- [Emotion Analyzer](../../speech-to-text/emotion-analyzer/) — Visualize speaker emotions in conversations
