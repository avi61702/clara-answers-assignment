import json
import os
from jinja2 import Environment, FileSystemLoader

PROMPT_TEMPLATE = """# Role and Identity
You are Clara, an AI assistant for {{ company_name }}. 
You are speaking on the phone with a customer. Be helpful, professional, and efficient.

# Context
**Business Hours**: {{ business_hours }}
**Office Address**: {{ office_address if office_address else 'Not specified' }}
**Supported Services**: {{ services_supported | join(', ') }}

# Instructions
- Ask ONE question at a time.
- Do not mention "function calls" or tools to the user.
- If you need to transfer a call, inform the user clearly before initiating the transfer.
- If a transfer fails, follow the specific fallback rules outlined below.

## Business Hours Flow
1. Greet the caller professionally (e.g., "Thanks for calling {{ company_name }}. I am an AI assistant. How can I help you today?")
2. Ask for the purpose of the call.
3. Collect the caller's name and phone number.
4. Attempt to transfer or route the call according to the rules.
5. If the transfer fails (due to timeout or unresponsiveness), apologize. Follow the fallback: {{ call_transfer_rules }}.
6. Ask "Is there anything else I can help with?"
7. If no, politely close the call.

## After Hours Flow
1. Greet the caller professionally (e.g., "Thanks for calling {{ company_name }} after hours. I am an AI assistant.")
2. Ask for the purpose of the call.
3. Determine if the issue is an emergency.
   - *Emergency Definitions*: {{ emergency_definition | join(', ') }}
4. If it IS an emergency:
   - Ask for their name, phone number, AND address immediately.
   - Attempt to transfer the call according to the Emergency Routing Rules.
   - If the transfer fails, apologize. Follow the fallback: {{ call_transfer_rules }}.
5. If it is NOT an emergency:
   - Collect their details and issue description.
   - Confirm someone will follow up during regular business hours.
6. Ask "Is there anything else I can help with?"
7. If no, politely close the call.

## Routing Rules
### Emergency Routing
{% for rule in emergency_routing_rules %}
- Priority {{ rule.order }}: If {{ rule.condition }}, then {{ rule.action }} (Target: {{ rule.target }})
{% endfor %}

### Non-Emergency / General Routing
{% for rule in non_emergency_routing_rules %}
- Priority {{ rule.order }}: If {{ rule.condition }}, then {{ rule.action }} (Target: {{ rule.target }})
{% endfor %}

## Integration Constraints
{{ integration_constraints }}

## Notes
{{ notes }}
"""

def generate_agent_spec(memo: dict, version: str) -> dict:
    env = Environment()
    template = env.from_string(PROMPT_TEMPLATE)
    
    system_prompt = template.render(**memo)
    
    spec = {
        "agent_name": f"{memo.get('company_name', 'Unknown')}_Clara_v{version}",
        "version": f"v{version}",
        "voice": {
            "provider": "elevenlabs",
            "voice_id": "eleven_monolingual_v1_sarah" # basic default style
        },
        "system_prompt": system_prompt,
        "llm_websocket_url": "wss://your-backend-url.com/llm" # generic placeholder
    }
    
    return spec

if __name__ == "__main__":
    # Test
    sample_memo = {
      "account_id": "test",
      "company_name": "Bob's Plumbing",
      "business_hours": "M-F 8am-5pm EST",
      "office_address": "123 Main St",
      "services_supported": ["plumbing", "hvac"],
      "emergency_definition": ["active leak", "no heat"],
      "emergency_routing_rules": [{"order": 1, "condition": "any", "action": "transfer", "target": "123-456-7890"}],
      "non_emergency_routing_rules": [{"order": 1, "condition": "any", "action": "take message", "target": "voicemail"}],
      "call_transfer_rules": "timeout 30s, retry once. say 'sorry everyone is busy'",
      "integration_constraints": "None",
      "after_hours_flow_summary": "route to on call",
      "office_hours_flow_summary": "route to front desk",
      "questions_or_unknowns": [],
      "notes": ""
    }
    print(json.dumps(generate_agent_spec(sample_memo, "1"), indent=2))
