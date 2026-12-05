"""Central configuration. Everything comes from environment variables / .env.

Nothing here is hardcoded: the model name and API key are never given defaults.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    llm_provider: str = "openai"
    llm_api_key: str | None = None
    llm_model: str | None = None
    llm_base_url: str | None = None
    db_path: str = "vision.db"
    history_messages: int = 20          # max stored messages sent as context
    max_tool_rounds: int = 5            # model<->tool loop bound per message
    tool_timeout_seconds: int = 20
    max_tool_output_chars: int = 8000
    max_input_chars: int = 4000
    rate_limit_messages: int = 10       # per conversation...
    rate_limit_window_seconds: int = 60  # ...per window
    confirmation_ttl_seconds: int = 600
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 2
    llm_max_output_tokens: int = 1024
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        minimums = {
            "history_messages": 0,
            "max_tool_rounds": 0,
            "tool_timeout_seconds": 1,
            "max_tool_output_chars": 1,
            "max_input_chars": 1,
            "rate_limit_messages": 1,
            "rate_limit_window_seconds": 1,
            "confirmation_ttl_seconds": 1,
            "llm_timeout_seconds": 1,
            "llm_max_retries": 0,
            "llm_max_output_tokens": 1,
        }
        for name, minimum in minimums.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise ConfigError(f"{name} must be an integer greater than or equal to {minimum}")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigError("VISION_LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL")
        if self.llm_provider not in {"openai", "anthropic", "groq", "nvidia", "openai_compatible"}:
            raise ConfigError(
                "LLM_PROVIDER must be openai, anthropic, groq, nvidia, or openai_compatible"
            )
        if self.llm_provider == "openai_compatible" and not self.llm_base_url:
            raise ConfigError("LLM_BASE_URL is required when LLM_PROVIDER=openai_compatible")

    @classmethod
    def from_env(cls, env_file: str | None = None) -> "Settings":
        load_dotenv(env_file)
        provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
        provider_keys = {
            "openai": os.getenv("OPENAI_API_KEY"),
            "anthropic": os.getenv("ANTHROPIC_API_KEY"),
            "groq": os.getenv("GROQ_API_KEY"),
            "nvidia": os.getenv("NVIDIA_API_KEY"),
            "openai_compatible": None,
        }
        provider_models = {
            "openai": os.getenv("OPENAI_MODEL"),
            "anthropic": os.getenv("ANTHROPIC_MODEL"),
            "groq": os.getenv("GROQ_MODEL"),
            "nvidia": os.getenv("NVIDIA_MODEL"),
            "openai_compatible": None,
        }
        return cls(
            llm_provider=provider,
            llm_api_key=os.getenv("LLM_API_KEY") or provider_keys.get(provider) or None,
            llm_model=os.getenv("LLM_MODEL") or provider_models.get(provider) or None,
            llm_base_url=os.getenv("LLM_BASE_URL") or None,
            db_path=os.getenv("VISION_DB_PATH", "vision.db"),
            history_messages=_int("VISION_HISTORY_MESSAGES", 20),
            max_tool_rounds=_int("VISION_MAX_TOOL_ROUNDS", 5),
            tool_timeout_seconds=_int("VISION_TOOL_TIMEOUT_SECONDS", 20),
            max_tool_output_chars=_int("VISION_MAX_TOOL_OUTPUT_CHARS", 8000),
            max_input_chars=_int("VISION_MAX_INPUT_CHARS", 4000),
            rate_limit_messages=_int("VISION_RATE_LIMIT_MESSAGES", 10),
            rate_limit_window_seconds=_int("VISION_RATE_LIMIT_WINDOW_SECONDS", 60),
            confirmation_ttl_seconds=_int("VISION_CONFIRMATION_TTL_SECONDS", 600),
            llm_timeout_seconds=_int("VISION_LLM_TIMEOUT_SECONDS", 60),
            llm_max_retries=_int("VISION_LLM_MAX_RETRIES", 2),
            llm_max_output_tokens=_int("VISION_LLM_MAX_OUTPUT_TOKENS", 1024),
            log_level=os.getenv("VISION_LOG_LEVEL", "INFO").upper(),
        )

    def require_llm(self) -> tuple[str, str]:
        key_variable = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "groq": "GROQ_API_KEY",
            "nvidia": "NVIDIA_API_KEY",
            "openai_compatible": "LLM_API_KEY",
        }[self.llm_provider]
        if not self.llm_api_key:
            raise ConfigError(f"{key_variable} is missing (set it in .env)")
        if not self.llm_model:
            model_variable = {
                "openai": "OPENAI_MODEL or LLM_MODEL",
                "anthropic": "ANTHROPIC_MODEL or LLM_MODEL",
                "groq": "GROQ_MODEL or LLM_MODEL",
                "nvidia": "NVIDIA_MODEL or LLM_MODEL",
                "openai_compatible": "LLM_MODEL",
            }[self.llm_provider]
            raise ConfigError(f"{model_variable} is missing; set it to a model ID available to this provider")
        return self.llm_api_key, self.llm_model
