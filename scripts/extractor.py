import os
import json
import asyncio
from pydantic import BaseModel, Field
from typing import List, Optional
from google import genai
from dotenv import load_dotenv

load_dotenv()

class RoutingRule(BaseModel):
    condition: str = Field(description="When this rule applies")
    action: str = Field(description="What to do (e.g., call dispatcher, leave voicemail)")
    target: Optional[str] = Field(description="Who to contact or where to route")
    order: Optional[int] = Field(description="Priority order of this rule")

class AccountMemo(BaseModel):
    account_id: str = Field(description="The unique identifier for the account")
    company_name: str = Field(description="The name of the company")
    business_hours: str = Field(description="Days, start time, end time, and timezone")
    office_address: Optional[str] = Field(description="Physical address if mentioned")
    services_supported: List[str] = Field(description="List of services the company provides")
    emergency_definition: List[str] = Field(description="List of triggers or conditions that qualify as an emergency")
    emergency_routing_rules: List[RoutingRule] = Field(description="Rules for handling emergency calls")
    non_emergency_routing_rules: List[RoutingRule] = Field(description="Rules for handling non-emergency calls")
    call_transfer_rules: str = Field(description="Timeouts, retries, and what to say if a transfer fails")
    integration_constraints: str = Field(description="Any specific rules about interacting with software systems like ServiceTrade")
    after_hours_flow_summary: str = Field(description="High-level summary of how after-hours calls should be handled")
    office_hours_flow_summary: str = Field(description="High-level summary of how office-hours calls should be handled")
    questions_or_unknowns: List[str] = Field(description="Any important missing information or vague details that need clarification")
    notes: str = Field(description="Short summary/notes about the account configuration")

async def extract_memo_from_transcript(transcript: str, account_id: str, is_demo: bool = True, existing_memo: Optional[dict] = None) -> AccountMemo:
    """
    Extracts structured data from a transcript. 
    If it's a demo, it generates a fresh memo.
    If it's an onboarding call, it takes the existing memo and updates it based on the new transcript.
    """
    
    system_prompt = """You are an expert conversational AI configuration engineer. 
Your job is to analyze transcripts of sales and onboarding calls to extract operational rules and configuration parameters for an AI voice assistant (Clara).
Analyze the provided transcript carefully. Extrapolate ONLY explicitly stated information. DO NOT invent or hallucinate details.
If information is missing or unclear, document it in the `questions_or_unknowns` field.

Ensure the output adheres strictly to the requested JSON schema."""

    if is_demo:
        user_prompt = f"""This is a Demo call. Extract the preliminary account configuration from this transcript. Do not assume any details not explicitly discussed.
        
Transcript:
{transcript}
"""
    else:
        user_prompt = f"""This is an Onboarding call. You are provided with the preliminary configuration (v1) generated from the demo call.
Update the configuration based on the new onboarding transcript. Resolve any ambiguities, add new constraints, and precisely define the routing logic.
If the onboarding call contradicts the demo call, the onboarding call takes precedence.

Existing Configuration (v1):
{json.dumps(existing_memo, indent=2)}

New Onboarding Transcript:
{transcript}
"""

    if os.getenv("GEMINI_API_KEY"):
         client = genai.Client()
         response = client.models.generate_content(
             model="gemini-2.5-flash",
             contents=[system_prompt, user_prompt],
             config={"response_mime_type": "application/json", "response_schema": AccountMemo}
         )
         raw_response = response.text
         
         try:
              parsed_data = json.loads(raw_response)
              parsed_data['account_id'] = account_id # Enforce correct ID
              return AccountMemo(**parsed_data)
         except Exception as e:
              print(f"Validation error for {account_id}: {e}")
              raise
    else:
         print("No GEMINI_API_KEY found. Returning mocked response for demonstration.")
         # Fallback mock for zero-cost reproduction without an API key
         if is_demo:
             return AccountMemo(
                 account_id=account_id,
                 company_name="Apex Plumbing",
                 business_hours="M-F 8-5 EST",
                 office_address="Main St, Smithville",
                 services_supported=["plumbing", "hvac"],
                 emergency_definition=["water leak", "no heat"],
                 emergency_routing_rules=[RoutingRule(condition="is emergency", action="call", target="cell phone", order=1)],
                 non_emergency_routing_rules=[RoutingRule(condition="not emergency", action="take message", target="voicemail", order=1)],
                 call_transfer_rules="timeout 30s, retry once.",
                 integration_constraints="Requires Housecall Pro but do not use yet",
                 after_hours_flow_summary="Route emergencies to cell, otherwise voicemail",
                 office_hours_flow_summary="Route to front desk",
                 questions_or_unknowns=[],
                 notes="Preliminary demo config"
             )
         else:
              return AccountMemo(
                 account_id=account_id,
                 company_name="Apex Plumbing",
                 business_hours="M-F 8-4:30 EST",
                 office_address="Main St, Smithville",
                 services_supported=["plumbing", "hvac"],
                 emergency_definition=["water leak", "no heat", "gas smell"],
                 emergency_routing_rules=[
                     RoutingRule(condition="is emergency", action="call", target="pager 555-0200", order=1),
                     RoutingRule(condition="pager fails after 45s", action="call", target="cell 555-0100", order=2)
                 ],
                 non_emergency_routing_rules=[RoutingRule(condition="not emergency", action="take message", target="voicemail", order=1)],
                 call_transfer_rules="timeout 45s, retry once.",
                 integration_constraints="Never schedule appointments on Sundays. Uses Housecall Pro.",
                 after_hours_flow_summary="Page tech, then call cell, otherwise voicemail",
                 office_hours_flow_summary="Route to Sarah at 555-0199",
                 questions_or_unknowns=[],
                 notes="Updated via onboarding call"
             )

if __name__ == "__main__":
    # Quick test
    async def test():
        sample_transcript = "Hi, this is Bob from Bob's Plumbing. We handle emergency leaks 24/7. Our regular hours are 8 to 5 EST Monday to Friday. During the day, transfer calls to my cell. After hours, if it's a leak, page the on-call plumber. Otherwise take a message."
        memo = await extract_memo_from_transcript(sample_transcript, "test_account", is_demo=True)
        print(json.dumps(memo.model_dump(), indent=2))
        
    asyncio.run(test())
