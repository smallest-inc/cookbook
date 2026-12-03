// Server-side calls to the Smallest Atoms API, shared by local-server.js and api/*.js (Vercel).
// The API key never reaches the browser: the browser gets a short-lived, single-use wct_ token.
const BASE = "https://api.smallest.ai/atoms/v1";

// Use cases the browser may start. Set each agent ID in an env var (see .env.example).
export const USECASES = {
  homestay: { env: "AGENT_HOMESTAY", fallback: "", outbound: false },
  cashew: { env: "AGENT_CASHEW", fallback: "", outbound: true },
  safety: { env: "AGENT_SAFETY", fallback: "", outbound: false },
  roast: { env: "AGENT_ROAST", fallback: "", outbound: false },
};

// Variables the browser is allowed to set per use case (everything else is ignored).
const ALLOWED_VARS = {
  homestay: [],
  cashew: ["lead_name", "company_name", "city", "enquiry_source", "enquiry_text", "lead_email"],
  safety: ["worker_name", "worker_email"],
  roast: ["roast_level"],
};

function agentFor(usecase) {
  const u = Object.hasOwn(USECASES, String(usecase)) ? USECASES[usecase] : null;
  if (!u) throw Object.assign(new Error(`Unknown use case: ${usecase}`), { status: 400 });
  const id = (process.env[u.env] || u.fallback).trim();
  if (!id) throw Object.assign(new Error(`Set ${u.env} to your agent ID`), { status: 500 });
  return id;
}

function cleanVars(usecase, vars) {
  const out = {};
  for (const k of ALLOWED_VARS[usecase] || []) {
    const v = vars && vars[k];
    if (typeof v === "string" && v.trim()) out[k] = v.trim().slice(0, 120);
  }
  return out;
}

function headers() {
  const key = (process.env.SMALLEST_API_KEY || "").trim();
  if (!key) throw Object.assign(new Error("SMALLEST_API_KEY is not set"), { status: 500 });
  return { Authorization: `Bearer ${key}`, "Content-Type": "application/json" };
}

async function call(path, init = {}) {
  const r = await fetch(BASE + path, { ...init, headers: headers() });
  const json = await r.json().catch(() => ({}));
  if (!r.ok) {
    const msg = (json?.errors && json.errors.join(", ")) || json?.message || `${path.split("?")[0]} failed (${r.status})`;
    throw Object.assign(new Error(r.status === 401 ? `${msg}: check SMALLEST_API_KEY belongs to the agent's org` : msg), { status: 502 });
  }
  return json;
}

// Single-use webcall token for the browser SDK.
// Call IDs handed to the browser are signed, so /api/outcome only answers for calls this page started.
export function signCall(id) { return createHmac("sha256", canvasSecret()).update("call:" + id).digest("hex").slice(0, 32); }
function validCallSig(id, sig) {
  const a = Buffer.from(signCall(id)), b = Buffer.from(String(sig || ""));
  return a.length === b.length && timingSafeEqual(a, b);
}

export async function registerCall(usecase, vars) {
  const agent_id = agentFor(usecase);
  const variables = cleanVars(usecase, vars);
  const body = { agent_id, mode: "webcall" };
  if (Object.keys(variables).length) body.variables = variables;
  const json = await call("/conversation/register-call", { method: "POST", body: JSON.stringify(body) });
  const d = json?.data || {};
  if (!d.access_token) throw Object.assign(new Error("register-call returned no token"), { status: 502 });
  const callId = d.callId || d.call_id || null;
  return { token: d.access_token, agentId: agent_id, callId, callSig: callId ? signCall(callId) : null };
}

// Real outbound phone call (cashew use case only), from one of the org's numbers.
// DEMO_PIN gates anything that dials a phone or reads past calls. On a hosted deploy (Vercel) with no
// DEMO_PIN set, those are refused; running locally without a PIN is allowed.
function pinOk(pin) {
  const demoPin = (process.env.DEMO_PIN || "").trim();
  if (!demoPin) return !process.env.VERCEL;
  return String(pin || "").trim() === demoPin;
}

export async function outbound(usecase, phone, vars, pin) {
  // DEMO_PIN keeps a public deployment from being used to dial arbitrary numbers.
  if (!pinOk(pin)) throw Object.assign(new Error("Phone calls need the demo PIN. Open the page with ?pin=YOUR_PIN once."), { status: 403 });
  if (!Object.hasOwn(USECASES, String(usecase)) || !USECASES[usecase].outbound) throw Object.assign(new Error("Phone calls are not enabled for this use case"), { status: 400 });
  const phoneNumber = String(phone || "").replace(/[\s-]/g, "");
  if (!/^\+[1-9]\d{7,14}$/.test(phoneNumber)) throw Object.assign(new Error("Enter the number with country code, like +9198XXXXXXXX"), { status: 400 });
  const prefix = (process.env.ALLOWED_PREFIX ?? "+91").trim();
  if (prefix && !phoneNumber.startsWith(prefix)) throw Object.assign(new Error(`Only ${prefix} numbers can be called from this demo`), { status: 400 });
  const fromNumber = (process.env.FROM_NUMBER || "").trim();
  if (!fromNumber) throw Object.assign(new Error("FROM_NUMBER is not set on the server"), { status: 500 });
  const variables = { ...cleanVars(usecase, vars), lead_phone: phoneNumber };
  const json = await call("/conversation/outbound", {
    method: "POST",
    body: JSON.stringify({ agentId: agentFor(usecase), phoneNumber, fromNumber, variables }),
  });
  const d = json?.data || {};
  const callId = d.conversationId || d.callId || d.conversation_id || null;
  return { callId, callSig: callId ? signCall(callId) : null };
}

// Post-call analytics for a call; falls back to the agent's latest call when no callId is known.
export async function outcome(usecase, callId, pin, sig) {
  const agentId = agentFor(usecase);
  let id = callId;
  // A specific call needs the signature this server gave out when the call started, or the demo PIN.
  if (id && !validCallSig(id, sig) && !pinOk(pin)) throw Object.assign(new Error("Call not found"), { status: 404 });
  if (!id) {
    // "Latest call" replay is for the presenter only: it needs the demo PIN.
    if (!pinOk(pin)) throw Object.assign(new Error("Replaying the latest call needs the demo PIN"), { status: 403 });
    const list = await call(`/conversation?agentIds=${agentId}&page=1&limit=1`);
    const logs = list?.data?.logs || list?.data || [];
    id = logs[0]?.callId;
    if (!id) return { ready: false, callId: null };
  }
  const json = await call(`/conversation/${encodeURIComponent(id)}`);
  const d = json?.data || json || {};
  const owner = typeof d.agent === "string" ? d.agent : d.agent?._id || d.agentId;
  if (owner !== agentId) throw Object.assign(new Error("Call not found"), { status: 404 });
  const pca = d.postCallAnalytics || {};
  const metrics = (pca.dispositionMetrics || []).map((m) => ({
    id: m.identifier, value: m.value, confidence: m.confidence, reasoning: m.reasoning, type: m.dispositionMetricType,
  }));
  const ready = !!pca.summary || metrics.some((m) => m.value !== undefined && m.value !== null && m.value !== "");
  const transcript = (d.transcript || []).map((t) => ({ role: t.role || t.speaker, text: t.content || t.text || "" })).filter((t) => t.text);
  return { ready, callId: id, status: d.status, duration: d.duration, summary: pca.summary || "", metrics, transcript };
}

// Latest rows from the Google Sheet lead log (Apps Script web app, doGet). Optional.
export async function leads(pin) {
  if (!pinOk(pin)) throw Object.assign(new Error("The lead sheet needs the demo PIN"), { status: 403 });
  const url = (process.env.LEAD_SHEET_URL || "").trim();
  if (!url) return { configured: false, leads: [] };
  const r = await fetch(url + (url.includes("?") ? "&" : "?") + "limit=30", { redirect: "follow" });
  const json = await r.json().catch(() => ({}));
  // Contact details people leave on the canvas form stay in the sheet only, never on this public tab.
  // Only the fields the Lead sheet tab shows; phone and email never leave the server.
  const SHOW = ["received_at", "lead_name", "company", "city", "products", "quantity", "buyer_type", "delivery_city", "timeline", "lead_temperature", "next_step"];
  const rows = (json.leads || []).filter((l) => l.source !== CANVAS_SOURCE).slice(0, 8);
  return { configured: true, leads: rows.map((l) => Object.fromEntries(SHOW.map((k) => [k, l[k] ?? ""]))) };
}

// ---------------- Canvas: build an agent from a filled-in agent canvas ----------------
// Disabled unless CANVAS_CODE is set. Agents made here are signed with an HMAC so /api/token
// only starts calls for agents this endpoint created.
import { createHmac, timingSafeEqual } from "node:crypto";

function canvasSecret() { return (process.env.CANVAS_SECRET || process.env.SMALLEST_API_KEY || "").trim(); }
export function signAgent(id) { return createHmac("sha256", canvasSecret()).update("canvas:" + id).digest("hex").slice(0, 32); }
function validSig(id, sig) {
  const a = Buffer.from(signAgent(id)), b = Buffer.from(String(sig || ""));
  return a.length === b.length && timingSafeEqual(a, b);
}

const LANGS = { en: "English", hi: "Hindi", mr: "Marathi" };
const VOICES = { female: { model: "waves_lightning_v3_1_pro_10_26", voiceId: "khushi", gender: "female" },
                 male: { model: "waves_lightning_v3_1_pro_10_26", voiceId: "harsh", gender: "male" } };

function txt(v, max = 300) { return typeof v === "string" ? v.replace(/\s+/g, " ").trim().slice(0, max) : ""; }
function lines(v, maxLines, max = 200) {
  const arr = Array.isArray(v) ? v : String(v || "").split(/\n/);
  return arr.map((x) => txt(x, max)).filter(Boolean).slice(0, maxLines);
}

export function canvasPrompt(c) {
  const facts = c.facts.map((f) => `- ${f}`).join("\n");
  const qs = c.questions.length ? c.questions.map((q, i) => `   ${i + 1}. ${q}`).join("\n") : "   (none: just answer their question)";
  const never = c.never.map((n) => `- ${n}`).join("\n");
  const help = {
    message: "Take a message: ask for their name and phone number, read the number back once, and say the owner will call back.",
    callback: "Say the owner will call them back. Ask for their name and phone number, and read the number back once.",
    transfer: "Say the owner will call them back, because you can't transfer this call yet. Ask for their name and phone number, and read the number back once.",
  }[c.cantHelp] || "Say the owner will call them back, and ask for their name and phone number.";
  return `## Role and goal
You are ${c.agentName}, answering phone calls for ${c.business}.
The calls are about: ${c.call}.
A good call ends with the caller's question answered and a clear next step.
You are an AI assistant. If someone asks, say so plainly.

## What you know
${facts}
Phone lines blur words, so a caller's words may come through slightly wrong. If what you heard sounds close to something listed here (for example \"shorts\" when you sell shirts), assume they mean the listed item and answer with it: \"Shirt stitching? That's 650 rupees.\" Only if nothing listed is close, say the owner will get back to them. Don't guess prices, because a wrong price or promise costs the business a customer.

## Call flow
1. Find out what the caller needs.
2. Answer from What you know, one thing at a time.
3. When it helps, ask these, one at a time:
${qs}
4. Before you end, sum up the next step in one sentence and ask if there is anything else.

## When you can't help, and ending the call
- ${help}
- After saying goodbye, end the call.

## Never
${never ? never + "\n" : ""}- Never make up prices, offers or availability, because only the owner can confirm them.
`;
}

export function parseCanvas(b) {
  const c = {
    business: txt(b.business, 200).replace(/[.\s]+$/, ""), call: txt(b.call, 200).replace(/[.\s]+$/, ""), agentName: txt(b.agentName, 40) || "Asha",
    gender: b.gender === "male" ? "male" : "female",
    languages: (Array.isArray(b.languages) ? b.languages : []).filter((l) => LANGS[l]),
    firstMessage: txt(b.firstMessage, 300), facts: lines(b.facts, 8), questions: lines(b.questions, 6),
    never: lines(b.never, 5), cantHelp: ["message", "callback", "transfer"].includes(b.cantHelp) ? b.cantHelp : "callback",
    words: lines(b.words, 6, 80),
  };
  if (!c.languages.length) c.languages = ["en"];
  if (!c.business || !c.call || !c.facts.length) throw Object.assign(new Error("Fill in your business, the call, and at least one fact."), { status: 400 });
  if (!c.firstMessage) c.firstMessage = `Hello, this is ${c.agentName} from ${c.business}. How can I help you today?`;
  return c;
}

const CANVAS_SOURCE = "workshop canvas";

// Optional: people who tick the consent box leave their contact details for a follow-up.
async function saveCanvasContact(body, c, agentId) {
  const url = (process.env.LEAD_SHEET_URL || "").trim();
  if (!url || body.consent !== true) return false;
  const lead = { lead_name: txt(body.contactName, 80), phone: txt(body.contactPhone, 20), email: txt(body.contactEmail, 120) };
  if (!lead.lead_name && !lead.phone && !lead.email) return false;
  const row = { ...lead, company: c.business, notes: `${c.call} | agent ${agentId}`, enquiry_source: (process.env.EVENT_NAME || "Workshop canvas").slice(0, 80), source: CANVAS_SOURCE };
  try { await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(row), redirect: "follow" }); return true; }
  catch { return false; }
}

export async function createCanvasAgent(body) {
  const code = (process.env.CANVAS_CODE || "").trim();
  if (!code) throw Object.assign(new Error("The canvas builder is switched off."), { status: 403 });
  if (txt(body.code, 40).toLowerCase() !== code.toLowerCase()) throw Object.assign(new Error("That event code is not right."), { status: 403 });
  const c = parseCanvas(body);
  const created = await call("/agent", { method: "POST", body: JSON.stringify({ name: ("Canvas - " + c.business.replace(/[^A-Za-z0-9 .,()\-]/g, " ")).replace(/\s+/g, " ").trim().slice(0, 60), description: "Built from the workshop agent canvas", workflowType: "single_prompt" }) });
  const id = typeof created.data === "string" ? created.data : created.data?._id;
  if (!id) throw Object.assign(new Error("Could not create the agent"), { status: 502 });
  const br = await call(`/agent/${id}/branches`);
  const branch = (br.data?.branches || []).map((x) => x.branch || x).find((x) => x.isDefault)?._id;
  if (!branch) throw Object.assign(new Error("Agent has no default branch"), { status: 502 });
  const pron = c.words.map((w) => w.split(/\s*(?:=|→|->|:)\s*/)).filter((p) => p.length === 2 && p[0] && p[1]).map(([word, pronunciation]) => ({ word, pronunciation }));
  const draft = {
    firstMessage: c.firstMessage, slmModel: "electron", transcriberType: "pulse",
    language: { default: c.languages[0], supported: c.languages, switching: { isEnabled: c.languages.length > 1, minWordsForDetection: 2, strongSignalThreshold: 0.7, weakSignalThreshold: 0.3, minConsecutiveForWeakThresholdSwitch: 2 } },
    synthesizer: { voiceConfig: VOICES[c.gender], speed: 1, consistency: 0.5, similarity: 0, enhancement: 1, sampleRate: 24000, numberPronunciationLanguage: "auto" },
    timezone: { label: "(GMT+5:30) Chennai, Kolkata, Mumbai, New Delhi", offset: 5.5 },
    backgroundSound: "office", allowInterruptions: true, interruptionBackoffTimer: 0.5, speechFormatting: true,
    smartTurnConfig: { isEnabled: true, waitTimeInSecs: 2.0 },
    llmIdleTimeoutConfig: { chatTimeoutTimeInSecs: 60, webcallTimeoutTimeInSecs: 15, telephonyTimeoutTimeInSecs: 15, maxRetries: 2 },
    sessionTimeoutConfig: { timeoutTimeInSecs: 300 },
    pronunciationDicts: pron, defaultVariables: {}, redactionConfig: { isEnabled: false },
    singlePromptConfig: { prompt: canvasPrompt(c), tools: [{ name: "end_call", description: "End the call after you have said goodbye.", type: "end_call" }], toolRefs: [] },
    postCallAnalyticsConfig: { summaryPrompt: "Summarise the call in 2 sentences.", useInternalAnalyticsModel: true, useReasoningModel: false, successMetrics: [], dispositionMetrics: [] },
  };
  await call(`/agent/${id}/branches/${branch}/draft`, { method: "PUT", body: JSON.stringify(draft) });
  await call(`/agent/${id}/branches/${branch}/draft/publish`, { method: "POST", body: JSON.stringify({ label: "canvas" }) });
  await saveCanvasContact(body, c, id);
  return { agentId: id, sig: signAgent(id), agentName: c.agentName, prompt: canvasPrompt(c), firstMessage: c.firstMessage };
}

export async function registerCanvasCall(agentId, sig) {
  if (!/^[a-f0-9]{24}$/.test(String(agentId || "")) || !validSig(agentId, sig)) throw Object.assign(new Error("Unknown agent"), { status: 403 });
  const json = await call("/conversation/register-call", { method: "POST", body: JSON.stringify({ agent_id: agentId, mode: "webcall" }) });
  const d = json?.data || {};
  if (!d.access_token) throw Object.assign(new Error("register-call returned no token"), { status: 502 });
  return { token: d.access_token, agentId, callId: d.callId || d.call_id || null };
}
