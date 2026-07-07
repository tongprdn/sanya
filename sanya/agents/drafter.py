"""Agent 2: Generates the final legal document from template + data."""
from openai import AsyncOpenAI
from config import settings
from sanya.models import ContractData

client = AsyncOpenAI(
    api_key=settings.deepseek_api_key,
    base_url=settings.deepseek_base_url,
)

SYSTEM_PROMPT = """You are a Thai legal document drafter. You receive a contract template
and structured data. Your job is to produce a complete, formal Thai legal document.

Rules:
- Use formal Thai legal language (ภาษากฎหมาย)
- Fill in ALL placeholders with the provided data
- Do not add or remove clauses unless instructed
- Output only the final document text, no commentary"""


async def draft(template: str, data: ContractData) -> str:
    """Generate final contract document."""
    user_prompt = f"""Template:
{template}

Contract Data:
{data.model_dump_json(indent=2)}

Generate the completed contract document."""

    response = await client.chat.completions.create(
        model=settings.deepseek_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
    )

    return response.choices[0].message.content
