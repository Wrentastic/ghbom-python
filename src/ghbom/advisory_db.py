import importlib.resources
import json
from dataclasses import dataclass
from fnmatch import fnmatch
from typing import Optional


class AdvisoryDatabaseError(Exception):
    pass


_db: Optional[list[dict]] = None
_db_version: Optional[str] = None


def _load_db() -> list[dict]:
    global _db
    if _db is None:
        try:
            data = importlib.resources.read_text("ghbom.data", "advisories.json")
            _db = json.loads(data)
        except Exception as e:
            raise AdvisoryDatabaseError(f"Failed to load advisory database: {e}")
    return _db


def get_advisory_db_version() -> str:
    global _db_version
    if _db_version is None:
        _db_version = "2026-03-27"
    return _db_version


def match_action(action_name: str) -> list[dict]:
    advisories = _load_db()
    matches = []
    for advisory in advisories:
        pattern = advisory.get("action_pattern", "")
        if pattern.startswith("/") and pattern.endswith("/"):
            import re
            try:
                if re.match(pattern[1:-1], action_name):
                    matches.append(advisory)
            except re.error:
                pass
        elif fnmatch(action_name, pattern):
            matches.append(advisory)
        elif action_name == pattern:
            matches.append(advisory)
    return matches
