from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str | None
    auto_create_tables: bool
    allowed_origins: list[str]
    use_llm: bool
    llm_provider: str | None
    openai_api_key: str | None
    supabase_url: str | None


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    if os.getenv("MEETMIND_LOAD_DOTENV", "1").strip().lower() in {"1", "true", "yes", "on"}:
        load_dotenv()

    raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173")
    return Settings(
        database_url=os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DATABASE_URL"),
        auto_create_tables=_as_bool(os.getenv("AUTO_CREATE_TABLES"), default=True),
        allowed_origins=[origin.strip() for origin in raw_origins.split(",") if origin.strip()],
        use_llm=_as_bool(os.getenv("USE_LLM"), default=False),
        llm_provider=os.getenv("LLM_PROVIDER"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        supabase_url=os.getenv("SUPABASE_URL"),
    )
