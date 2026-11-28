"""LLM invocation service with fast failover, deterministic fallback, and usage auditing."""
import collections
import json
import logging
import time
from pathlib import Path
from typing import Type, TypeVar, Optional, Any, Dict, Deque
from pydantic import BaseModel
from config.settings import llm_settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)
REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"

# Rate limit: Max 25 requests per 60 seconds (user constraint)
MAX_REQUESTS_PER_MINUTE = 25
RATE_LIMIT_WINDOW = 60.0
MAX_ACCEPTABLE_RATE_LIMIT_WAIT = 2.5  # seconds to sleep before falling back


class LLMService:
    def __init__(self):
        self.settings = llm_settings
        self._provider = self.settings.provider.lower()
        self._groq_client = None
        self._gemini_client = None
        self._is_offline = False
        
        # Rate limiting state
        self._request_timestamps: Deque[float] = collections.deque()
        
        # Call counters and audit state
        self.calls_attempted = 0
        self.calls_succeeded = 0
        self.calls_fallback = 0
        self.last_call_used_llm = False
        self.last_error = None
        
        self._init_client()
        self._save_status()

    def _init_client(self):
        """Initializes provider client if credentials and packages exist."""
        if not self.settings.enable_llm:
            return

        # 1. Groq Provider
        if self._provider == "groq" or self.settings.groq_api_key:
            api_key = self.settings.groq_api_key.strip() if self.settings.groq_api_key else ""
            if api_key:
                try:
                    from groq import Groq
                    # Wait up to 5.0s for LLM response before falling back
                    self._groq_client = Groq(api_key=api_key, max_retries=0, timeout=5.0)
                    self._provider = "groq"
                except Exception as e:
                    self.last_error = f"Groq init error: {e}"
                    logger.warning(f"Could not initialize Groq: {e}")

        # 2. Gemini Provider
        if self._provider == "gemini" and self.settings.gemini_api_key:
            api_key = self.settings.gemini_api_key.strip()
            if api_key:
                try:
                    from google import genai
                    self._gemini_client = genai.Client(api_key=api_key)
                except Exception as e:
                    self.last_error = f"Gemini init error: {e}"
                    logger.warning(f"Could not initialize google.genai: {e}")

    def _acquire_rate_limit_slot(self) -> bool:
        """Enforces strict 25 RPM cap.
        
        Returns:
            True if slot is granted (after brief wait if necessary),
            False if wait would exceed 2.5s (triggers graceful fallback).
        """
        now = time.time()
        # Purge timestamps outside the 60s sliding window
        while self._request_timestamps and now - self._request_timestamps[0] >= RATE_LIMIT_WINDOW:
            self._request_timestamps.popleft()

        if len(self._request_timestamps) < MAX_REQUESTS_PER_MINUTE:
            self._request_timestamps.append(time.time())
            return True

        # Need to wait for oldest timestamp to expire
        oldest = self._request_timestamps[0]
        wait_time = RATE_LIMIT_WINDOW - (now - oldest) + 0.05
        if wait_time <= MAX_ACCEPTABLE_RATE_LIMIT_WAIT:
            time.sleep(max(0.01, wait_time))
            self._request_timestamps.popleft()
            self._request_timestamps.append(time.time())
            return True

        # Wait too long -> use high performance fallback engine without stalling
        return False

    @property
    def is_available(self) -> bool:
        return (self._groq_client is not None) or (self._gemini_client is not None)

    def _save_status(self):
        """Persists current LLM usage metadata to reports/llm_execution_status.json."""
        try:
            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            status_path = REPORTS_DIR / "llm_execution_status.json"
            with open(status_path, "w", encoding="utf-8") as fh:
                json.dump(self.get_summary(), fh, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def get_summary(self) -> Dict[str, Any]:
        has_llm = self.calls_succeeded > 0
        if has_llm:
            mode = f"LLM-Driven ({self.settings.model_name} via {self._provider.upper()})"
        elif self.calls_fallback > 0:
            mode = "Deterministic Fallback Engine"
        else:
            mode = f"Ready ({self.settings.model_name} via {self._provider.upper()})"

        return {
            "provider": self._provider,
            "model_name": self.settings.model_name,
            "temperature": self.settings.temperature,
            "is_available": self.is_available,
            "is_offline": self._is_offline,
            "calls_attempted": self.calls_attempted,
            "calls_succeeded": self.calls_succeeded,
            "calls_fallback": self.calls_fallback,
            "execution_mode": mode,
            "llm_used": has_llm,
            "fallback_used": self.calls_fallback > 0,
            "fallback_reason": self.last_error,
        }

    def invoke_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
        fallback_factory: Any
    ) -> T:
        """Invokes LLM with structured output or immediately executes fallback."""
        self.calls_attempted += 1

        if not self.is_available or self._is_offline:
            self.calls_fallback += 1
            self.last_call_used_llm = False
            self._save_status()
            return fallback_factory()

        # Enforce max 25 requests per minute
        if not self._acquire_rate_limit_slot():
            self.calls_fallback += 1
            self.last_call_used_llm = False
            self.last_error = "Rate limit threshold reached (25 RPM capped); executed deterministic fallback"
            self._save_status()
            return fallback_factory()

        try:
            # A. Groq execution
            if self._groq_client is not None:
                json_schema_prompt = (
                    f"{system_prompt}\n\nYou MUST reply in valid JSON adhering strictly to this schema:\n"
                    f"{json.dumps(schema.model_json_schema())}\n\nReturn ONLY the JSON object."
                )
                chat = self._groq_client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": json_schema_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    model=self.settings.model_name,
                    response_format={"type": "json_object"},
                    temperature=self.settings.temperature,
                )
                content = chat.choices[0].message.content
                if content:
                    parsed_dict = json.loads(content)
                    self.calls_succeeded += 1
                    self.last_call_used_llm = True
                    self._save_status()
                    return schema.model_validate(parsed_dict)

            # B. Gemini execution
            elif self._gemini_client is not None:
                response = self._gemini_client.models.generate_content(
                    model=self.settings.model_name,
                    contents=f"{system_prompt}\n\nUser:\n{user_prompt}",
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": schema,
                        "temperature": self.settings.temperature,
                    }
                )
                if response and response.text:
                    parsed_dict = json.loads(response.text)
                    self.calls_succeeded += 1
                    self.last_call_used_llm = True
                    self._save_status()
                    return schema.model_validate(parsed_dict)

        except Exception as e:
            err_str = str(e).lower()
            # Only mark offline on actual socket connection errors, NOT on 429 rate limit or timeout
            if "connecterror" in err_str or "getaddrinfo" in err_str or "network unreachable" in err_str:
                self._is_offline = True
            self.last_error = f"{type(e).__name__}: {e}"
            logger.info(f"LLM call diverted to deterministic fallback ({type(e).__name__})")

        self.calls_fallback += 1
        self.last_call_used_llm = False
        self._save_status()
        return fallback_factory()


llm_service = LLMService()
