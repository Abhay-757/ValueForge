"""Runtime and model configuration module."""
import os
from dataclasses import dataclass
from pathlib import Path

# Load .env if present
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    else:
        # Check .env.example as fallback
        example_env = Path(__file__).resolve().parent.parent / ".env.example"
        if example_env.exists():
            load_dotenv(example_env)
except Exception:
    pass


@dataclass
class LLMSettings:
    provider: str = os.getenv("SELLER_LLM_PROVIDER", "groq")
    model_name: str = os.getenv("SELLER_MODEL_NAME", "openai/gpt-oss-120b")
    temperature: float = float(os.getenv("SELLER_TEMPERATURE", "0.2"))
    timeout_seconds: float = float(os.getenv("SELLER_TIMEOUT", "10.0"))
    max_retries: int = int(os.getenv("SELLER_MAX_RETRIES", "1"))
    enable_llm: bool = os.getenv("SELLER_ENABLE_LLM", "true").lower() in ("true", "1", "yes")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")


@dataclass
class NegotiationSettings:
    min_concession_factor: float = 0.25
    concession_curve_power: float = 1.4
    bundle_discount_incentive: float = 0.05
    max_revision_attempts: int = 3
    walk_away_on_deadlock_round: int = 9


llm_settings = LLMSettings()
negotiation_settings = NegotiationSettings()
