"""Supabase PostgreSQL — chat history and session state."""
from supabase import create_client, Client
from config import settings
from sanya.models import Message, ContractData

_client: Client = create_client(settings.supabase_url, settings.supabase_service_key)


def get_history(session_id: str) -> list[Message]:
    rows = (
        _client.table("messages")
        .select("role, content")
        .eq("session_id", session_id)
        .order("created_at")
        .execute()
        .data
    )
    return [Message(**r) for r in rows]


def save_message(session_id: str, message: Message) -> None:
    _client.table("messages").insert({
        "session_id": session_id,
        "role": message.role,
        "content": message.content,
    }).execute()


def get_contract_data(session_id: str) -> ContractData | None:
    rows = (
        _client.table("sessions")
        .select("contract_data")
        .eq("session_id", session_id)
        .execute()
        .data
    )
    if rows and rows[0]["contract_data"]:
        return ContractData(**rows[0]["contract_data"])
    return None


def save_contract_data(session_id: str, data: ContractData) -> None:
    _client.table("sessions").upsert({
        "session_id": session_id,
        "contract_data": data.model_dump(),
    }).execute()
