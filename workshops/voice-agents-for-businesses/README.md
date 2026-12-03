# Voice agents for businesses (workshop)

Everything from the Smallest AI voice agent workshop for small businesses at the U.S.-India Super Intelligence Gateway Business Adoption Program, GCCI Panaji, Goa, 4 December 2026: four ready agents, the worksheets, a demo web app, and a guide to build your own.

All businesses are fictional. The prompts and settings are real and tested on phone calls.

Slides from the session: [voice-agents-for-businesses.pdf](slides/voice-agents-for-businesses.pdf).

## Build your own

**No code, about an hour**
1. Fill in the [agent canvas](handout/AGENT_CANVAS.md) ([printable PDF](handout/print/agent-canvas.pdf)).
2. Sign up at [app.smallest.ai](https://app.smallest.ai). New accounts get free credit.
3. Agents > Start from scratch, single prompt. Paste the [prompt template](handout/PROMPT_TEMPLATE.md) and fill the brackets from your canvas, or copy one of the finished prompts below and change it to your business.
4. Pick a voice, add your languages, and test with Test agent > Webcall.
5. Fix what you hear with the [settings cheat sheet](handout/SETTINGS_CHEATSHEET.md). Change one setting at a time. Press Publish to make changes live.
6. Connect a phone number (see below) for incoming calls, or upload a lead list to [Campaigns](https://docs.smallest.ai/voice-agents/telephony/campaigns) for outgoing calls.

**With ChatGPT, Claude or a coding agent, three steps**
Paste [this prompt](handout/BUILD_WITH_AI.md) into your AI assistant and answer its questions. A coding agent (Claude Code, Cursor, Codex) creates the agent in your account; it needs an API key from Developer > API Keys in app.smallest.ai. ChatGPT or Claude on the web writes everything for you to paste into app.smallest.ai.

How to write a good voice agent prompt: the [prompting guide](https://docs.smallest.ai/models/llm/prompting-guide).

## Requirements

- An account at [app.smallest.ai](https://app.smallest.ai) (the no-code path needs nothing else)
- Python 3.10+ for the scripts and the SDK example
- Node.js 18+ for the demo app

## Structure

```
voice-agents-for-businesses/
├── agents/                 # one folder per agent: prompt.md, config.json (+ knowledge/ for Casa Kokum)
├── handout/                # agent canvas, prompt template, settings cheat sheet, build with AI, printable PDF
├── demo-app/               # browser demo, phone canvas builder, Vercel functions
├── integrations/           # Google Sheet lead log (Apps Script)
├── scripts/                # build_kb.py, build_agents.py
├── developer/              # lead qualifier with the Python SDK
└── slides/                 # the workshop deck (PDF)
```

## Get a phone number

1. In [app.smallest.ai](https://app.smallest.ai): Phone Numbers > Add number. Pick a country and a provider, choose a number, and click Rent number. Numbers are billed monthly, and the first month is prorated.
2. India numbers need a one-time compliance approval first: your legal business name (as on the Certificate of Incorporation), a registration certificate and a GST certificate, up to 5 MB each. Once approved, you can rent the number.
3. Already have a business number? Forward calls from it to the agent's number, or connect your own lines over SIP.
4. Open the agent's Phone numbers tab and attach the number: "Answers on" for incoming calls, "Dials from" for the caller ID on outgoing calls.

Full guide: [Phone numbers](https://docs.smallest.ai/voice-agents/telephony/phone-numbers) and [SIP trunking](https://docs.smallest.ai/voice-agents/telephony/phone-numbers/sip-trunking).

## The agents

| Agent | Type | What it does | Languages |
|---|---|---|---|
| [Casa Kokum front desk](agents/01-casa-kokum-front-desk) | Inbound | Homestay enquiries, answers house questions from a guest guide (knowledge base), holds the room on Google Calendar, emails the confirmation | English, Hindi, Marathi |
| [Mhadei Cashew lead qualifier](agents/02-mhadei-cashew-lead-qualifier) | Outbound | Calls new enquiries, qualifies them, emails the catalogue, books a sales callback, logs the lead to Google Sheets | English, Hindi, Marathi |
| [Plant safety line](agents/03-plant-safety-line) | Inbound | Workers report incidents. Calm first aid one step at a time, tells the worker the control room is alerted, emails the ticket (simulated, see Notes) | English, Hindi, Marathi |
| [Fausto Uncle](agents/04-goa-roast) | Inbound, just for fun | A Goan uncle who roasts your business (gentle or savage), then gives one real voice agent idea | English, Hindi, Marathi |

Each folder has `prompt.md` (the full prompt, ready to copy) and `config.json` (every setting: voice, languages, turn-taking, pronunciation dictionary, tools, post-call metrics).

What each one teaches:
- **Casa Kokum:** facts the agent must not invent (rates, peak season, minimum stay), prompt or knowledge base, reading back an email, Google Calendar and Gmail tools, a pronunciation dictionary for local names, post-call metrics.
- **Mhadei Cashew:** per-call variables, an API tool that writes to a Google Sheet ([Apps Script](integrations/google-sheet-lead-log)), hot, warm or cold lead scoring, voicemail detection, "call me later".
- **Plant safety line:** a calm tone for emergencies, one instruction per turn, never reading out ticket numbers, fast turn-taking, denoising for noisy floors.
- **Fausto Uncle:** the same platform with different instructions becomes a character. A variable (`roast_level`) changes its behaviour per call.

## Create the agents in your account

Connect Gmail and Google Calendar under Integrations first if you want the email and calendar tools; the build script skips tools that are not connected and prints which ones.

```bash
export SMALLEST_API_KEY=your-smallest-api-key-here
export LEAD_WEBHOOK_URL=https://script.google.com/macros/s/.../exec   # optional: the Apps Script URL from integrations/google-sheet-lead-log
python3 scripts/build_kb.py       # uploads the Casa Kokum guest guide to a knowledge base
python3 scripts/build_agents.py   # creates and publishes the agents from agents/*/
```

Agent IDs are saved to `agents/agents.lock.json`, so later runs update the same agents.

## Demo web app

`demo-app/` is the app used on stage: talk to each agent in the browser with a live transcript and the post-call fields, get a real outbound call from the cashew agent, see leads land in the Sheet, and a phone-friendly agent canvas (`/canvas`) that builds an agent from a form.

```bash
cd demo-app
cp .env.example .env.local   # add your API key and agent IDs
npm start                    # http://localhost:3000
```

Or deploy it to Vercel with the same environment variables. The API key stays on the server; the browser gets a short-lived, single-use call token.

- `DEMO_PIN` protects phone calls, the "latest call" replay and the Lead sheet tab. On Vercel they are refused until it is set. Open the page once with `?pin=<your PIN>`. Results of a call started from the page show without the PIN, using the signed call ID the server returns. If no call ID comes back (some browser calls), the page looks up the latest call, which needs the PIN.
- `LEAD_SHEET_URL` is the same Apps Script URL as `LEAD_WEBHOOK_URL` above. The script refuses requests until you set `SHARED_SECRET` in it; add `?key=<secret>` to every copy of the URL.
- The canvas builder is off unless `CANVAS_CODE` is set. It creates agents in your account, so switch it off after your event.
- Event-specific text lives in `demo-app/index.html` (the header line), `demo-app/usecases.js` (the business cards) and `demo-app/canvas.html` (the consent line). Change it for your own event.

## For developers

[`developer/lead-qualifier-sdk`](developer/lead-qualifier-sdk) builds the lead qualifier with the Python SDK: the agent, a tool and a webhook to your own server, which verifies the signature and sends a Telegram alert for hot leads. `call_leads.py` places outbound calls from a CSV.

## Notes

- The plant safety line is a demo. The control room alert and ticket number are simulated in the prompt; nothing is sent to a real control room. A real safety line must follow your site's emergency procedures and point to 112.
- The plant safety prompt was written before the [prompting guide](https://docs.smallest.ai/models/llm/prompting-guide) and uses capitals for emphasis. Follow the guide and the template for new prompts.
- Konkani is not supported yet. The agents reply in English, Hindi or Marathi.
- Timezone offsets in agent config are in hours (`5.5` for India).
- Links in the prompts (payment, catalogue) use `.example` domains. Replace them with your own.

Docs: [docs.smallest.ai](https://docs.smallest.ai)
