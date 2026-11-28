"""Structured logging and audit tracing service."""
import json
import os
import time
from pathlib import Path
from typing import Dict, Any, Optional

HERE = Path(__file__).resolve().parent.parent
LOGS_DIR = HERE / "logs"
LOGS_DIR.mkdir(exist_ok=True)


class NegotiationLogger:
    def __init__(self, run_id: Optional[str] = None):
        self.run_id = run_id or f"run_{int(time.time())}"
        self.log_file = LOGS_DIR / f"{self.run_id}_audit.jsonl"

    def log_event(self, event_type: str, session_id: str, round_num: int, payload: Dict[str, Any]):
        """Records an audit trace event to the JSONL log file."""
        record = {
            "timestamp": time.time(),
            "run_id": self.run_id,
            "session_id": session_id,
            "round": round_num,
            "event_type": event_type,
            "payload": payload,
        }
        try:
            with open(self.log_file, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:
            pass  # Non-blocking logging


default_logger = NegotiationLogger()
