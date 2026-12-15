# Speech-to-Speech

Full-duplex voice conversations with [Hydra](https://docs.smallest.ai/models/speech-to-speech/overview): stream microphone audio in, receive streamed spoken responses back over one WebSocket. No separate STT/LLM/TTS pipeline to wire up.

## Endpoint

```
wss://api.smallest.ai/waves/v1/s2s?model=hydra-v1.1&api_key=<SMALLEST_API_KEY>
```

Every frame is JSON, discriminated by `type` (`session.*`, `input_audio_buffer.*`, `response.*`, `conversation.item.*`, `error`). Audio travels as base64 PCM16 at 16 kHz. See the [Hydra realtime guide](https://docs.smallest.ai/models/speech-to-speech/overview) for the full event reference.

With the Python SDK:

```python
from smallestai import SmallestAI

client = SmallestAI()
with client.waves.speech_to_speech.connect() as socket:
    ...
```

## Examples

- [Python Quickstart](./python-quickstart/): minimal headless client. Streams a WAV file as paced live audio, prints the reply transcript, saves the spoken response to `reply.wav`.
- [Hydra Realtime Demo](./hydra-realtime-demo/) — Next.js browser client with multi-agent presets (companion, restaurant, banking), client-side tool calling, a wire-log of every WebSocket frame, and persona/voice editing. Mirror of [smallest-inc/hydra_agents](https://github.com/smallest-inc/hydra_agents).
- [Leonida Scanner](./leonida-scanner/): a browser walkie-talkie game. Channel 6 is a live Hydra news chopper pilot who flies with tool calls (`fly_to`, `follow`, `spotlight`), with every call shown on screen. Channels 1 to 5 are Lightning radio chatter you can talk back to through Pulse and Electron. Python standard library server, pre-built UI. [Live demo](https://leonida-scanner.vercel.app).
