
from functools import lru_cache

from supabase import Client, create_client

from app.core.config import settings


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """
    Initialize and cache the Supabase client.

    The client uses the backend secret key.
    Never expose this client or its credentials to the frontend.
    """

    if not settings.SUPABASE_URL:
        raise ValueError("SUPABASE_URL is not configured.")

    if not settings.SUPABASE_SECRET_KEY:
        raise ValueError("SUPABASE_SECRET_KEY is not configured.")

    client = create_client(
        settings.SUPABASE_URL,
        settings.SUPABASE_SECRET_KEY
    )

    return client
