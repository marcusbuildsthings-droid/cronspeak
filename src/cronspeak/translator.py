"""High-level translator classes for cronspeak."""

from typing import List, Optional
from datetime import datetime
from .parser import parse_human, explain_cron, get_next_runs


class HumanToCron:
    """Translate human-readable schedules to cron expressions."""
    
    @staticmethod
    def translate(text: str) -> str:
        """Convert human text to cron expression."""
        return parse_human(text)
    
    @staticmethod
    def translate_with_validation(text: str, count: int = 3) -> dict:
        """Convert and validate by showing next runs."""
        expr = parse_human(text)
        runs = get_next_runs(expr, count)
        return {
            "input": text,
            "cron": expr,
            "explanation": explain_cron(expr),
            "next_runs": [r.isoformat() for r in runs]
        }


class CronToHuman:
    """Translate cron expressions to human-readable text."""
    
    @staticmethod
    def translate(expr: str) -> str:
        """Convert cron expression to human text."""
        return explain_cron(expr)
    
    @staticmethod
    def translate_with_runs(expr: str, count: int = 5, base_time: Optional[datetime] = None) -> dict:
        """Convert and show next runs."""
        explanation = explain_cron(expr)
        runs = get_next_runs(expr, count, base_time)
        return {
            "cron": expr,
            "explanation": explanation,
            "next_runs": [r.isoformat() for r in runs]
        }
