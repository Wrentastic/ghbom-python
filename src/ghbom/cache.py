import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from ghbom.models import OrgCache, RepoCacheEntry


def _cache_dir() -> Path:
    cache_home = Path.home() / ".ghbom" / "cache"
    cache_home.mkdir(parents=True, exist_ok=True)
    return cache_home


def _cache_file(org: str) -> Path:
    return _cache_dir() / f"{org}.json"


def _datetime_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _datetime_deserializer(dct: dict) -> dict:
    for key in ("last_scanned", "last_full_scan"):
        if key in dct and isinstance(dct[key], str):
            dct[key] = datetime.fromisoformat(dct[key])
    return dct


def load_cache(org: str) -> Optional[OrgCache]:
    cache_path = _cache_file(org)
    if not cache_path.exists():
        return None
    try:
        data = json.loads(cache_path.read_text(), object_hook=_datetime_deserializer)
        repos = {}
        for repo_name, repo_data in data.get("repos", {}).items():
            repos[repo_name] = RepoCacheEntry(
                last_scanned=repo_data.get("last_scanned", datetime.min),
                commit=repo_data.get("commit", ""),
                finding_count=repo_data.get("finding_count", 0),
                workflows_checked=repo_data.get("workflows_checked", []),
            )
        return OrgCache(
            org=org,
            last_full_scan=data.get("last_full_scan", datetime.min),
            repos=repos,
        )
    except (json.JSONDecodeError, KeyError, OSError):
        return None


def save_cache(org: str, cache: OrgCache) -> None:
    data = {
        "org": org,
        "last_full_scan": cache.last_full_scan,
        "repos": {
            repo_name: {
                "last_scanned": entry.last_scanned,
                "commit": entry.commit,
                "finding_count": entry.finding_count,
                "workflows_checked": entry.workflows_checked,
            }
            for repo_name, entry in cache.repos.items()
        },
    }
    cache_path = _cache_file(org)
    tmp_path = cache_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(data, indent=2, default=_datetime_serializer))
    tmp_path.rename(cache_path)


def should_skip_repo(cache: Optional[OrgCache], repo: str, current_commit: str) -> bool:
    if cache is None:
        return False
    entry = cache.repos.get(repo)
    if entry is None:
        return False
    return entry.commit == current_commit


def update_repo_entry(
    cache: OrgCache,
    repo: str,
    commit: str,
    finding_count: int,
    workflows_checked: list[str],
) -> None:
    cache.repos[repo] = RepoCacheEntry(
        last_scanned=datetime.now(timezone.utc),
        commit=commit,
        finding_count=finding_count,
        workflows_checked=workflows_checked,
    )
