"""Supabase Storage — templates and uploaded files."""
from supabase import create_client, Client
from config import settings

_client: Client = create_client(settings.supabase_url, settings.supabase_service_key)
_bucket = settings.supabase_storage_bucket


def download_template(template_name: str) -> str:
    """Download a legal template and return its text content."""
    response = _client.storage.from_(_bucket).download(f"templates/{template_name}")
    return response.decode("utf-8")


def upload_user_file(session_id: str, filename: str, data: bytes) -> str:
    """Upload a user file and return its storage path."""
    path = f"uploads/{session_id}/{filename}"
    _client.storage.from_(_bucket).upload(path, data, {"upsert": "true"})
    return path


def delete_user_file(path: str) -> None:
    _client.storage.from_(_bucket).remove([path])
