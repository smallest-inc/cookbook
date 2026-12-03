#!/usr/bin/env python3
"""Create (or update) a lead-qualification voice agent from business.json, using the Smallest AI Python SDK.

What it sets up on Atoms:
  - the agent, its prompt, voice, languages and turn-taking settings
  - a `save_lead` tool that POSTs each qualified lead to YOUR server (server.py)
  - post-call metrics (lead temperature, next step, products, quantity)
  - a webhook so Atoms sends you the call summary when analysis is done

Usage:
  pip install -r requirements.txt
  export SMALLEST_API_KEY=sk_...
  export PUBLIC_URL=https://<your-ngrok-subdomain>.ngrok-free.app   # where server.py is reachable
  export TOOL_SECRET=...   # same value as for server.py; sent as X-Tool-Secret on every save_lead call
  python create_agent.py
"""
import json
import os
import sys
from pathlib import Path

from smallestai import SmallestAI

HERE = Path(__file__).parent
STATE = HERE / ".agent.json"   # remembers the agent id between runs

PROMPT = """You are on an outbound phone call. This is a spoken conversation, not a chat.

## Language
Start in English. From your second turn, reply in the language the customer speaks ({languages}). Switch only when they switch.

## Identity
You are {agent_name} from {business_name} in {city}. You are calling {{{{lead_name}}}} from {{{{company_name}}}}, who enquired: "{{{{enquiry_text}}}}". You are an AI assistant for the sales team; say so if asked.

## Style
One or two short sentences per turn. One question at a time. No lists or markdown. Say prices and numbers the way people say them.

## Flow
1. Greet them, say why you are calling, and ask if it is a good time. If not, ask when to call back, save the lead with next step "callback_later", and end politely. If they ask not to be called, apologise, save the lead as "do_not_call", and end.
2. Ask these one at a time, skipping anything you already know:
{questions}
3. Answer their questions using only these facts: {what_you_sell}
4. Hot lead rule: {hot_lead_rule} For a hot lead, offer a callback from {sales_contact} and agree a time.
5. Ask for their email, read it back saying "at" and "dot", and wait for them to confirm.
6. Call save_lead once with everything you learned, then summarise the next step in one sentence, say goodbye and end the call.

## Guardrails
Never promise {never_promise}. Never invent facts. If you do not know, say {sales_contact} will follow up.
"""


def build_prompt(b):
    return PROMPT.format(
        languages=", ".join(b["languages"]),
        agent_name=b["agent_name"],
        business_name=b["business_name"],
        city=b["city"],
        questions="\n".join(f"   - {q}" for q in b["qualifying_questions"]),
        what_you_sell=b["what_you_sell"],
        hot_lead_rule=b["hot_lead_rule"],
        sales_contact=b["sales_contact"],
        never_promise=", ".join(b["never_promise"]),
    )


def main():
    b = json.loads((HERE / "business.json").read_text())
    tool_secret = os.environ.get("TOOL_SECRET", "")
    if len(tool_secret) < 16:
        sys.exit("Set TOOL_SECRET to a long random string (the same value server.py uses), for example: export TOOL_SECRET=$(openssl rand -hex 16)")
    public_url = os.environ.get("PUBLIC_URL", "").rstrip("/")
    if not public_url:
        sys.exit("Set PUBLIC_URL to where server.py is reachable (for example an ngrok https URL).")

    client = SmallestAI(api_key=os.environ["SMALLEST_API_KEY"])
    atoms = client.atoms

    # 1. Create the agent once; reuse it on later runs.
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    agent_id = state.get("agent_id")
    if not agent_id:
        res = atoms.agents.create_agent(name=f"{b['business_name']} Lead Qualifier (SDK)", workflow_type="single_prompt")
        agent_id = res.data if isinstance(res.data, str) else res.data.id
        STATE.write_text(json.dumps({"agent_id": agent_id}, indent=2))
        print("created agent", agent_id)

    # 2. Find the default branch, write the draft, publish.
    branches = atoms.agent_versioning_branches.list(agent_id)
    branch_id = next(x.branch.id for x in branches.data.branches if x.branch.is_default)

    save_lead = {
        "type": "api_call",
        "name": "save_lead",
        "description": "Save the qualified lead to the sales system. Call exactly once per call, before saying goodbye.",
        "url": f"{public_url}/tools/save-lead",
        "method": "POST",
        "timeout": 10000,
        "headers": {"Content-Type": "application/json", "X-Tool-Secret": tool_secret},
        "responseVariables": [{"variableName": "save_status", "jsonPath": "status"}],
        "llmParameters": [
            {"name": n, "type": "text", "required": True, "description": d} for n, d in [
                ("products", "Products they want."),
                ("quantity", "Quantity with unit and frequency, e.g. '50 kg monthly'."),
                ("buyer_type", "retailer, horeca, distributor, corporate_gifting, other or unknown."),
                ("delivery_city", "Delivery city."),
                ("timeline", "When they need the first delivery."),
                ("lead_temperature", "hot, warm, cold, not_interested or do_not_call."),
                ("next_step", "callback_booked, catalogue_sent, callback_later or none."),
                ("callback_time", "Agreed callback time in India time, or 'none'."),
                ("email", "Confirmed email, or 'unknown'."),
                ("notes", "One sentence for the sales head."),
            ]
        ],
        "requestBody": json.dumps({
            "lead_name": "{{lead_name}}", "company": "{{company_name}}", "phone": "{{lead_phone}}",
            "products": "{{products}}", "quantity": "{{quantity}}", "buyer_type": "{{buyer_type}}",
            "delivery_city": "{{delivery_city}}", "timeline": "{{timeline}}", "lead_temperature": "{{lead_temperature}}",
            "next_step": "{{next_step}}", "callback_time": "{{callback_time}}", "email": "{{email}}", "notes": "{{notes}}",
        }),
    }

    # The SDK's update_draft does not expose singlePromptConfig, postCallAnalyticsConfig or the
    # object form of timezone yet, so those go through additional_body_parameters.
    atoms.agent_versioning_branches.update_draft(
        agent_id, branch_id,
        first_message="Hello, am I speaking with {{lead_name}}? This is " + b["agent_name"] + " from " + b["business_name"] + ". You had enquired with us. Is this a good time for two minutes?",
        slm_model="electron",
        background_sound="office",
        language={"default": b["languages"][0], "supported": b["languages"],
                  "switching": {"isEnabled": len(b["languages"]) > 1, "minWordsForDetection": 2, "strongSignalThreshold": 0.7,
                                "weakSignalThreshold": 0.3, "minConsecutiveForWeakThresholdSwitch": 2}},
        synthesizer={"voiceConfig": {"model": "waves_lightning_v3_1_pro_10_26", "voiceId": b["voice_id"]}, "speed": 1},
        smart_turn_config={"isEnabled": True, "waitTimeInSecs": 1.8},
        denoising_config={"isEnabled": True},
        voice_mail_detection_config={"enabled": True, "endText": f"Hello, this is {b['agent_name']} from {b['business_name']}, returning your enquiry. We will email you the details. Thank you."},
        default_variables={"lead_name": "there", "company_name": "your business", "enquiry_text": "a product enquiry", "lead_phone": ""},
        request_options={"additional_body_parameters": {
            "timezone": {"label": "(GMT+5:30) Chennai, Kolkata, Mumbai, New Delhi", "offset": 5.5},  # offset is in hours
            "speechFormatting": True,
            "singlePromptConfig": {"prompt": build_prompt(b), "tools": [
                {"name": "end_call", "type": "end_call", "description": "End the call after saying goodbye."},
                save_lead,
            ]},
            "postCallAnalyticsConfig": {
                "summaryPrompt": "Summarise in 2 sentences for the sales head: need, quantity, timeline, next step.",
                "useInternalAnalyticsModel": True, "useReasoningModel": False, "successMetrics": [],
                "dispositionMetrics": [
                    {"identifier": "lead_temperature", "dispositionMetricType": "ENUM", "dispositionMetricPrompt": b["hot_lead_rule"] + " hot if so; warm = genuine but later or smaller; cold = price check only.", "choices": ["hot", "warm", "cold", "not_interested", "do_not_call"]},
                    {"identifier": "next_step", "dispositionMetricType": "ENUM", "dispositionMetricPrompt": "Agreed next step.", "choices": ["callback_booked", "catalogue_sent", "callback_later", "none"]},
                    {"identifier": "quantity", "dispositionMetricType": "STRING", "dispositionMetricPrompt": "Quantity and frequency, or 'unknown'."},
                ],
            },
        }},
    )
    pub = atoms.agent_versioning_branches.publish_draft(agent_id, branch_id, label="create_agent.py")
    print("published:", getattr(pub.data, "state", pub.data))

    # 3. Ask Atoms to POST the post-call analysis to our server.
    if not state.get("webhook_id"):
        wh = atoms.webhooks.create(
            endpoint=f"{public_url}/webhooks/atoms",
            description=f"{b['business_name']} lead qualifier: analytics",
            events=[{"agentId": agent_id, "eventType": "analytics-completed"}],
        )
        state = {"agent_id": agent_id, "webhook_id": getattr(wh.data, "id", None) or str(wh.data)}
        STATE.write_text(json.dumps(state, indent=2))
        print("webhook created. Copy its signing secret from the dashboard (Webhooks) into WEBHOOK_SECRET.")

    print(f"Agent: https://app.smallest.ai/dashboard/agents/{agent_id}")


if __name__ == "__main__":
    main()
