# Settings cheat sheet: common call problems and the fix

Most problems on real calls are fixed by a setting, not by rewriting the prompt. In the agent editor:
- **Speech** covers how the agent listens and talks.
- **Agent settings** covers session rules.
- **Languages** and **Voice** are on the Prompt page.

| What goes wrong on the call | Where to fix it | What to set |
|---|---|---|
| Says a name, place or product wrong ("Ma-poo-sa" for Mapusa) | Speech > Pronunciation dictionary | Add the word and how it should sound ("Maa-psa") |
| Cuts in while the caller is still giving an email or number | Speech > Smart turn detection > Wait time | Raise it (2 to 2.5 s for support calls). Lower it (1.5 s) for urgent lines |
| Talks over the caller | Speech > Allow interruptions | On. The caller can then stop the agent by speaking |
| Stops talking at every "hmm" or background sound | Speech > Interruption backoff timer, Voice detection > Confidence | Small backoff (0.5 to 1 s). Raise confidence and minimum volume |
| Noisy shop floor, road or kitchen confuses it | Speech > Denoising | On |
| Short answers ("yes", "thirty") get lost on a quiet line | Speech > Denoising, Voice detection > Minimum volume | Denoising off. Lower minimum volume a little |
| Says a unit or word differently from your customers ("kilo" vs "kg") | Prompt, plus Speech > Pronunciation dictionary | Tell it which word to say. Add a dictionary entry for how it should sound |
| Reads numbers, dates or prices oddly in the transcript | Speech > Speech formatting | On |
| Replies in English to a Hindi or Marathi caller | Prompt page > Languages | Add the languages, turn on language switching, and keep a Language section in the prompt |
| Talks too fast or too slow | Speech > Speech speed | 0.9 to 1.1 |
| Caller goes silent and the call never ends | Agent settings > End call on silence | 15 to 20 s, 2 to 3 retries |
| Outbound call reaches voicemail and keeps talking | Speech > Advanced voicemail detection | On, with a one-line message to leave |
| Hard to hear the caller's first words because the agent is still greeting | Speech > Mute user until first bot response | On for a short greeting, off for emergency lines |
| Agent should wait for the caller to speak first (inbound IVR style) | Speech > Wait for user to speak first | On |
| Calls run too long | Agent settings > Max session duration | 5 to 10 minutes for most MSME calls |
| Personal data appears in transcripts | Speech > Personal info redaction (PII) | On if you collect sensitive data |
| You want a summary and key fields after every call | Post call metrics | Add metrics: yes/no, choice lists, numbers, short text |
| You want the agent to do something (email, calendar, sheet) | Tools, plus Integrations | Connect Gmail or Calendar, or add an API call tool. Changes reach calls only after Publish |
| Transfer to a human does nothing | Tools > Transfer call, and Phone numbers | Switch the tool on, add your number, and set a "Transfer from" number |
| Agent doesn't know your house rules, menu or catalogue | Knowledge Base, then Agent > Tools > Knowledge base | Upload a PDF (up to 10 MB) or extract from your website URL. Keep prices and booking rules in the prompt; put occasional questions in the knowledge base |

Test after every change: Test agent > Webcall. Change one setting at a time.
