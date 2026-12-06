# Speech-to-Text

> **Powered by [Pulse STT](https://docs.smallest.ai/models/speech-to-text/overview)**

Convert audio to text using Smallest AI's Pulse Speech-to-Text API. Supports 30+ languages with industry-leading accuracy and speed.

## Examples

| Example | Description |
|---------|-------------|
| [Getting Started](./getting-started/) | Basic transcription - the simplest way to get started |
| [Word-Level Outputs](./word-level-outputs/) | Word timestamps and speaker diarization |
| [Subtitle Generation](./subtitle-generation/) | Generate SRT/VTT subtitles from audio or video |
| [Meeting Notes](./meeting-notes/) | Join meetings via Recall.ai, auto-identify speakers by name |
| [Podcast Summarizer](./podcast-summarizer/) | Transcribe and summarize podcasts with GPT-4o |
| [File Transcription](./file-transcription/) | Transcribe files with all advanced features |
| [Emotion Analyzer](./emotion-analyzer/) | Visualize speaker emotions across a conversation with interactive charts |

### Evaluation and Benchmarks

| Example | Description |
|---------|-------------|
| [STT WER Bench](../recipes/stt-wer-bench/) | WER/CER on your own audio, ESB or FLEURS, plus Pulse 2.0 latency, end-of-turn, emotion and gender. CSV and summary per run |
| [Benchmarks](./benchmarks/) | Single-file WER and tail-latency scripts for a small English or Hindi folder |

### WebSocket Examples

| Example | Description |
|---------|-------------|
| [Streaming Transcription](./websocket/streaming-text-output-transcription/) | Stream audio files via WebSocket |
| [Realtime Microphone](./websocket/realtime-microphone-transcription/) | Gradio web UI with live microphone transcription |
| [Jarvis Voice Assistant](./websocket/jarvis/) | Always-on assistant with wake word, LLM, and TTS |
| [Customer Harness](./customer-harness/) | Mic → augmentation → streaming/offline STT with reproduction recipes, preset profiles, browser latency UI |

## Quick Start

> **Prerequisites:** Make sure you've run `uv venv && uv pip install -r requirements.txt` at the repo root. See the [main README](../README.md#usage) for full setup.

```bash
export SMALLEST_API_KEY="your-api-key-here"
uv run speech-to-text/getting-started/python/transcribe.py recording.wav
```

Get your API key at [app.smallest.ai](https://app.smallest.ai/dashboard/api-keys).

## Supported Languages

`en` English · `es` Spanish · `fr` French · `de` German · `hi` Hindi · `zh` Chinese · `ja` Japanese · `ko` Korean · `pt` Portuguese · `ar` Arabic · and 20+ more

Use `multi` for automatic language detection.

## Documentation

- [Pulse STT Overview](https://docs.smallest.ai/models/speech-to-text/overview)
- [Pre-recorded Audio](https://docs.smallest.ai/models/speech-to-text/pre-recorded/quickstart)
- [Streaming Audio](https://docs.smallest.ai/models/speech-to-text/realtime-web-socket/quickstart)
- [Response Format](https://docs.smallest.ai/models/speech-to-text/realtime-web-socket/response-format)
- [API Reference](https://docs.smallest.ai/api-reference/models/speech-to-text/transcribe)
