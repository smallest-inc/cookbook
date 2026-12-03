# Lead qualifier in code

The Mhadei Cashew lead qualifier built with the Python SDK instead of the dashboard: the agent, a `save_lead` tool that writes to your own server during the call, and a webhook that sends the post-call analysis to the same server.

## Features

- The prompt is generated from `business.json`, so you change the business, not the code
- `save_lead` tool posts each lead to your server, which keeps `leads.csv` and can send a Telegram alert for hot leads
- Post-call webhook with HMAC signature verification
- `call_leads.py` calls every lead in a CSV

## Requirements

Python 3.10+, a Smallest AI API key, and a way to expose a local port (for example [ngrok](https://ngrok.com)).

```bash
pip install -r requirements.txt
cp .env.sample .env   # fill it in, then export the values in your shell
```

## Usage

1. Start your server and expose it:
   ```bash
   export TOOL_SECRET=$(openssl rand -hex 16)
   python server.py          # listens on :8080
   ngrok http 8080           # copy the https URL into PUBLIC_URL
   ```
2. Create the agent, its tool and its webhook:
   ```bash
   export SMALLEST_API_KEY=... PUBLIC_URL=... TOOL_SECRET=...   # same TOOL_SECRET as server.py
   python create_agent.py
   ```
   Copy the webhook's signing secret from Dashboard > Webhooks into `WEBHOOK_SECRET`, and restart `server.py` with it. Unsigned webhooks are rejected.
3. Call your leads:
   ```bash
   python call_leads.py leads_to_call.example.csv
   ```
4. Open http://localhost:8080 to see leads and call summaries. From outside your machine, add `?key=<TOOL_SECRET>`.

## How it works

| File | What it does |
|---|---|
| `business.json` | The business: products, prices, hot-lead rule, sales contact |
| `create_agent.py` | Creates the agent, the `save_lead` tool (sends `X-Tool-Secret`) and the webhook; saves IDs to `.agent.json` |
| `server.py` | `POST /tools/save-lead` (needs `X-Tool-Secret`), `POST /webhooks/atoms` (needs a valid `X-Signature`), `GET /` lead page |
| `call_leads.py` | Places one outbound call per CSV row |

For hundreds of leads, use Campaigns instead: they handle retries and concurrency. Start them during business hours.

## Next steps

- [Outbound calls](https://docs.smallest.ai/voice-agents/developer-guide/build/calling/outbound-calls)
- [Campaigns](https://docs.smallest.ai/voice-agents/telephony/campaigns)
