
from datetime import datetime, timedelta, timezone
from typing import Any

from app.database.connection import get_supabase_client


RETENTION_DAYS = 30


# --------------------------------------------------
# HELPER: GET CURRENT UTC TIME
# --------------------------------------------------

def get_current_time() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------
# 1. CREATE CONVERSATION
# --------------------------------------------------

def create_conversation(
    user_id: str,
    video_id: str,
    response_language: str = "English",
    title: str | None = None
) -> dict[str, Any]:
    """
    Create a conversation for a video owned by the user.
    The initial title is taken from the YouTube video title.
    """

    client = get_supabase_client()

    # Verify video ownership and fetch its metadata.
    video_response = (
        client.table("videos")
        .select("id, user_id, youtube_video_id, title, status")
        .eq("id", video_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )

    if not video_response.data:
        raise ValueError("Video not found or does not belong to this user.")

    video = video_response.data[0]

    # Video must be fully processed.
    if video["status"] != "ready":
        raise ValueError("Video ingestion is not complete.")

    # Use YouTube title as initial conversation title.
    if not title:
        title = video.get("title") or "New conversation"

    title = title.strip()[:100]

    now = get_current_time()
    expires_at = now + timedelta(days=RETENTION_DAYS)

    payload = {
        "user_id": user_id,
        "video_id": video_id,
        "title": title,
        "response_language": response_language,
        "last_message_at": now.isoformat(),
        "expires_at": expires_at.isoformat()
    }

    response = (
        client.table("conversations")
        .insert(payload)
        .execute()
    )

    if not response.data:
        raise RuntimeError("Conversation creation failed.")

    return response.data[0]


# --------------------------------------------------
# 2. GET CONVERSATION
# --------------------------------------------------

def get_conversation(
    conversation_id: str,
    user_id: str
) -> dict[str, Any] | None:
    """
    Retrieve an active conversation belonging to the user.
    """

    client = get_supabase_client()

    response = (
        client.table("conversations")
        .select("*")
        .eq("id", conversation_id)
        .eq("user_id", user_id)
        .gt("expires_at", get_current_time().isoformat())
        .limit(1)
        .execute()
    )

    return response.data[0] if response.data else None


# --------------------------------------------------
# 3. LIST USER CONVERSATIONS
# --------------------------------------------------

def list_conversations(user_id: str) -> list[dict[str, Any]]:
    """
    List all active conversations belonging to a user.
    Most recently active conversations appear first.
    """

    client = get_supabase_client()

    response = (
        client.table("conversations")
        .select("*")
        .eq("user_id", user_id)
        .gt("expires_at", get_current_time().isoformat())
        .order("last_message_at", desc=True)
        .execute()
    )

    return response.data or []


# --------------------------------------------------
# 4. GET CONVERSATION MESSAGES
# --------------------------------------------------

def get_conversation_messages(
    conversation_id: str
) -> list[dict[str, Any]]:
    """
    Retrieve messages in chronological order.

    The API must verify conversation ownership
    before calling this function.
    """

    client = get_supabase_client()

    response = (
        client.table("messages")
        .select("*")
        .eq("conversation_id", conversation_id)
        .order("created_at", desc=False)
        .execute()
    )

    return response.data or []


# --------------------------------------------------
# 5. ADD MESSAGE
# --------------------------------------------------

def add_message(
    conversation_id: str,
    role: str,
    content: str,
    sources: list[dict[str, Any]] | None = None,
    token_usage: dict[str, Any] | None = None,
    user_id: str | None = None
) -> dict[str, Any]:
    """
    Store a message and renew conversation expiry.

    If user_id is supplied, ownership is verified
    before inserting the message.
    """

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role.")

    if not content or not content.strip():
        raise ValueError("Message content cannot be empty.")

    client = get_supabase_client()

    # Verify conversation exists, is active and optionally owned.
    conversation_query = (
        client.table("conversations")
        .select("id, user_id, expires_at")
        .eq("id", conversation_id)
        .gt("expires_at", get_current_time().isoformat())
    )

    if user_id:
        conversation_query = conversation_query.eq("user_id", user_id)

    conversation_response = (
        conversation_query.limit(1).execute()
    )

    if not conversation_response.data:
        raise ValueError("Conversation not found or expired.")

    now = get_current_time()

    message_payload = {
        "conversation_id": conversation_id,
        "role": role,
        "content": content.strip(),
        "sources": sources or [],
        "token_usage": token_usage
    }

    # Insert message.
    message_response = (
        client.table("messages")
        .insert(message_payload)
        .execute()
    )

    if not message_response.data:
        raise RuntimeError("Message could not be saved.")

    # Renew retention period after a successful message.
    expires_at = now + timedelta(days=RETENTION_DAYS)

    client.table("conversations").update({
        "last_message_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
        "updated_at": now.isoformat()
    }).eq("id", conversation_id).execute()

    return message_response.data[0]


# --------------------------------------------------
# 6. DELETE CONVERSATION
# --------------------------------------------------

def delete_conversation(
    conversation_id: str,
    user_id: str
) -> bool:
    """
    Delete a conversation belonging to the user.
    Messages are deleted through database cascade.
    """

    client = get_supabase_client()

    response = (
        client.table("conversations")
        .delete()
        .eq("id", conversation_id)
        .eq("user_id", user_id)
        .execute()
    )

    return bool(response.data)


# --------------------------------------------------
# 7. RENAME CONVERSATION
# --------------------------------------------------

def rename_conversation(
    conversation_id: str,
    user_id: str,
    title: str
) -> dict[str, Any]:
    """
    Rename a conversation belonging to the user.
    """

    if not title or not title.strip():
        raise ValueError("Conversation title cannot be empty.")

    title = title.strip()

    if len(title) > 100:
        raise ValueError("Title cannot exceed 100 characters.")

    client = get_supabase_client()

    response = (
        client.table("conversations")
        .update({
            "title": title,
            "updated_at": get_current_time().isoformat()
        })
        .eq("id", conversation_id)
        .eq("user_id", user_id)
        .execute()
    )

    if not response.data:
        raise ValueError("Conversation not found.")

    return response.data[0]
