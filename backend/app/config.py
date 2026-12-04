from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Load .env from repo root or backend directory if present
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_ROOT_DIR = _BACKEND_DIR.parent

load_dotenv(_ROOT_DIR / ".env")
load_dotenv(_BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_base_url: str
    llm_model: str
    force_local: bool
    database_path: str
    max_tool_retries: int
    retry_backoff_seconds: float
    openai_provider: str = "OpenAI"
    secondary_llm_provider: str = "Secondary"
    secondary_llm_api_key: str = ""
    secondary_llm_base_url: str = ""
    secondary_llm_model: str = ""
    llm_timeout_seconds: float = 20.0

    @property
    def use_live_llm(self) -> bool:
        return bool(self.openai_api_key.strip()) and not self.force_local


def get_settings() -> Settings:
    raw_db = os.getenv("DATABASE_PATH", "./agentops.db").strip()
    db_path = Path(raw_db)
    if not db_path.is_absolute():
        db_path = (_BACKEND_DIR / db_path).resolve()

    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip(),
        llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
        force_local=os.getenv("AGENTOPS_FORCE_LOCAL", "false").strip().lower() in {"1", "true", "yes"},
        database_path=str(db_path),
        max_tool_retries=int(os.getenv("MAX_TOOL_RETRIES", "2")),
        retry_backoff_seconds=float(os.getenv("RETRY_BACKOFF_SECONDS", "0.45")),
        openai_provider=os.getenv("OPENAI_PROVIDER", "OpenAI").strip() or "OpenAI",
        secondary_llm_provider=os.getenv("SECONDARY_LLM_PROVIDER", "Secondary").strip() or "Secondary",
        secondary_llm_api_key=os.getenv("SECONDARY_LLM_API_KEY", "").strip(),
        secondary_llm_base_url=os.getenv("SECONDARY_LLM_BASE_URL", "").strip(),
        secondary_llm_model=os.getenv("SECONDARY_LLM_MODEL", "").strip(),
        llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "20")),
    )
