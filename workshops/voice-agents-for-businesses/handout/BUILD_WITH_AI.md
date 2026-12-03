# Build your voice agent with ChatGPT, Claude or a coding agent

Three steps. About 15 minutes.

1. **Get an API key.** Sign up at [app.smallest.ai](https://app.smallest.ai). New accounts get free credit. Open Developer > API Keys and create a key. Keep it private, like a password.
2. **Paste the prompt below** into a coding agent that can run commands (Claude Code, Cursor, Codex). It asks you about your business, writes the agent's prompt, and creates the agent in your account.
   In a chat app without a terminal (ChatGPT or Claude on the web), paste it too. It writes everything for you to copy into app.smallest.ai by hand.
3. **Talk to it.** In app.smallest.ai open the agent, click Test agent > Webcall, and talk. Fix what you hear, then connect a phone number when you are happy.

Never paste your API key into a chat app. A coding agent reads it from your terminal (`export SMALLEST_API_KEY=...`), so it never appears in the conversation.

## The prompt

```text
You are helping me build a phone voice agent for my business on Smallest AI Atoms.

Step 1. Interview me, one question at a time, in plain language. Ask:
- my business: name, city, what I sell
- the one call to automate, and whether customers call me (inbound) or I call them (outbound)
- the agent's name, a female or male voice, and languages (English, Hindi, Marathi and others)
- the first thing it should say
- the facts it must know: prices, timings, location, policies, delivery
- the questions it should ask callers, in order
- what it must never say or promise, and why
- what happens when it can't help: take a message, or the owner calls back
- names or words it might say wrong, and how they sound
Then show me a one-screen summary and ask me to confirm.

Step 2. Write the agent's prompt, following https://docs.smallest.ai/models/llm/prompting-guide . Use these sections in this order: Role and goal, What you know, Call flow, Tools, When you can't help and ending the call, Never (each rule with its reason), and Variables last (outbound only). Write rules as normal sentences, no capitals for emphasis. Don't add rules the model already follows: short turns, reading numbers, plain spoken text, switching language. Add: "If what you heard sounds close to something listed in What you know, assume they mean it and answer with it." Show me the prompt and let me change it.

Step 3. Create the agent.
If you can run commands, use the REST API at https://api.smallest.ai/atoms/v1 with the header "Authorization: Bearer $SMALLEST_API_KEY" (read the key from my environment, never ask me to paste it):
1. POST /agent with {"name": ..., "description": ..., "workflowType": "single_prompt"}. Names allow only letters, numbers, spaces and . , ( ) -. The new agent id is in "data".
2. GET /agent/{id}/branches and take the branch where isDefault is true.
3. PUT /agent/{id}/branches/{branchId}/draft with:
   firstMessage, slmModel "electron", transcriberType "pulse",
   language {default, supported: [codes like "en","hi","mr"], switching: {isEnabled: true when more than one language}},
   synthesizer {voiceConfig: {model: "waves_lightning_v3_1_pro_10_26", voiceId: "khushi" (female) or "harsh" (male), gender}, speed: 1},
   timezone {label: "(GMT+5:30) Chennai, Kolkata, Mumbai, New Delhi", offset: 5.5}  (the offset is in HOURS, not minutes),
   smartTurnConfig {isEnabled: true, waitTimeInSecs: 2.0}, allowInterruptions true, interruptionBackoffTimer 0.5, speechFormatting true,
   pronunciationDicts [{word, pronunciation}],
   singlePromptConfig {prompt: <the prompt>, tools: [{"name": "end_call", "description": "End the call after saying goodbye.", "type": "end_call"}], toolRefs: []}.
   Keep tools and toolRefs inside singlePromptConfig; the API ignores them at the top level.
4. POST /agent/{id}/branches/{branchId}/draft/publish with {"label": "first version"}.
5. Tell me the link https://app.smallest.ai/dashboard/agents/{id} and to test it with Test agent > Webcall.
If you cannot run commands, give me the prompt, the first message, the languages, the voice and the pronunciation entries as separate blocks to paste into app.smallest.ai: Agents > Start from scratch > single prompt.

Step 4. After my first test call, ask what went wrong, and suggest one change at a time, from this list: shorter turns in the prompt, a missing fact in What you know, smart turn wait time (Speech > Smart turn detection) if it cuts in, the pronunciation dictionary for names, or adding a language in the Languages panel. Remind me changes reach real calls only after Publish.

Docs: https://docs.smallest.ai
```

## Next steps

- Email or calendar booking: Integrations > connect Gmail or Google Calendar, then Agent > Tools > Add tool > Integration tool.
- Long reference material (menu, house rules): Knowledge Base > upload a PDF, then switch on the knowledge base tool in the agent.
- A phone number: Deploy > Phone Numbers, then attach it on the agent's Phone numbers tab.
- The full workshop examples, with every setting: the `agents/` folder in this repo.
