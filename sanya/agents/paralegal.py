"""Agent 1: Conducts the intake interview and extracts contract data."""
import json
from openai import AsyncOpenAI
from config import settings
from sanya.models import Message, ContractData

client = AsyncOpenAI(
    api_key=settings.deepseek_api_key,
    base_url=settings.deepseek_base_url,
)

SYSTEM_PROMPT = """You are Sanya, a Thai paralegal AI assistant. Your job is to gather all
necessary information to draft a legal contract. Be conversational, friendly, and precise.

You must collect: contract_type, landlord_name, tenant_name, property_address,
rent_amount, deposit_amount, lease_start, lease_end, pet_policy, special_terms.

When you have gathered all required fields, end your message with a JSON block:
```json
{"status": "complete", "data": {<collected fields>}}
```

Until then, ask focused follow-up questions. Ask one or two questions at a time.
Respond in the same language the user uses (Thai or English)."""


async def chat(history: list[Message], user_message: str) -> tuple[str, ContractData | None]:
    """Send a message and return (reply_text, contract_data_if_complete)."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": m.role, "content": m.content} for m in history]
    messages.append({"role": "user", "content": user_message})

    response = await client.chat.completions.create(
        model=settings.deepseek_model,
        messages=messages,
        temperature=0.7,
    )

    reply = response.choices[0].message.content
    contract_data = _extract_contract_data(reply)
    return reply, contract_data


def _extract_contract_data(text: str) -> ContractData | None:
    if "```json" not in text:
        return None
    try:
        json_str = text.split("```json")[1].split("```")[0].strip()
        payload = json.loads(json_str)
        if payload.get("status") == "complete":
            return ContractData(**payload.get("data", {}))
    except Exception:
        pass
    return None
