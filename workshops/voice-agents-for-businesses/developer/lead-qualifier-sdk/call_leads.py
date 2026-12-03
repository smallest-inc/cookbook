#!/usr/bin/env python3
"""Call every lead in leads_to_call.csv with the agent created by create_agent.py.

CSV columns: lead_name,company_name,phone,enquiry_text   (phone in E.164, e.g. +9198XXXXXXXX)

Usage:
  export SMALLEST_API_KEY=sk_...
  export FROM_PRODUCT_ID=...   # optional: id of the org phone number to call from (see the list printed below)
  python call_leads.py leads_to_call.csv

For hundreds of leads, use Campaigns instead (Dashboard > Campaigns, or atoms.campaigns in the SDK):
they handle retries and concurrency for you (start them during business hours; there is no calling-hours setting).
"""
import csv
import json
import os
import sys
import time
from pathlib import Path

from smallestai import SmallestAI

HERE = Path(__file__).parent


def main():
    agent_id = json.loads((HERE / ".agent.json").read_text())["agent_id"]
    atoms = SmallestAI(api_key=os.environ["SMALLEST_API_KEY"]).atoms

    from_id = os.environ.get("FROM_PRODUCT_ID")
    if not from_id:
        numbers = atoms.phone_numbers.list().data
        for n in numbers:
            print("number:", n.id, n.attributes.phone_number)
        from_id = numbers[0].id
        print("calling from", from_id)

    with open(sys.argv[1] if len(sys.argv) > 1 else HERE / "leads_to_call.csv") as f:
        for row in csv.DictReader(f):
            res = atoms.calls.start_outbound_call(
                agent_id=agent_id,
                phone_number=row["phone"],
                from_product_id=from_id,
                variables={"lead_name": row["lead_name"], "company_name": row["company_name"],
                           "enquiry_text": row["enquiry_text"], "lead_phone": row["phone"]},
            )
            print(row["company_name"], "->", res.data)
            time.sleep(2)  # be gentle; Campaigns handles pacing for large lists


if __name__ == "__main__":
    main()
