import pytest
import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch, MagicMock

from ghbom.cache import (
    load_cache,
    save_cache,
    should_skip_repo,
    update_repo_entry,
    _cache_dir,
)
from ghbom.models import OrgCache, RepoCacheEntry


def test_load_cache_missing_file():
    with patch("pathlib.Path.exists", return_value=False):
        result = load_cache("nonexistent")
        assert result is None


def test_load_cache_invalid_json():
    with patch("pathlib.Path.exists", return_value=True):
        with patch("pathlib.Path.read_text", return_value="not json"):
            result = load_cache("badorg")
            assert result is None


def test_load_cache_valid():
    cache_data = {
        "org": "testorg",
        "last_full_scan": "2026-03-27T10:00:00+00:00",
        "repos": {
            "testrepo": {
                "last_scanned": "2026-03-27T10:00:00+00:00",
                "commit": "abc123",
                "finding_count": 2,
                "workflows_checked": ["ci.yml"],
            }
        },
    }
    with patch("pathlib.Path.exists", return_value=True):
        with patch("pathlib.Path.read_text", return_value=json.dumps(cache_data)):
            result = load_cache("testorg")
            assert result is not None
            assert result.org == "testorg"
            assert "testrepo" in result.repos


def test_should_skip_repo_no_cache():
    result = should_skip_repo(None, "testrepo", "abc123")
    assert result is False


def test_should_skip_repo_new_commit():
    cache = OrgCache(
        org="testorg",
        last_full_scan=datetime.now(timezone.utc),
        repos={
            "testrepo": RepoCacheEntry(
                last_scanned=datetime.now(timezone.utc),
                commit="oldcommit",
                finding_count=0,
                workflows_checked=[],
            )
        },
    )
    result = should_skip_repo(cache, "testrepo", "newcommit")
    assert result is False


def test_should_skip_repo_same_commit():
    cache = OrgCache(
        org="testorg",
        last_full_scan=datetime.now(timezone.utc),
        repos={
            "testrepo": RepoCacheEntry(
                last_scanned=datetime.now(timezone.utc),
                commit="samecommit",
                finding_count=0,
                workflows_checked=[],
            )
        },
    )
    result = should_skip_repo(cache, "testrepo", "samecommit")
    assert result is True


def test_update_repo_entry():
    cache = OrgCache(
        org="testorg",
        last_full_scan=datetime.now(timezone.utc),
        repos={},
    )
    update_repo_entry(cache, "newrepo", "commit123", 3, ["ci.yml", "deploy.yml"])
    assert "newrepo" in cache.repos
    assert cache.repos["newrepo"].commit == "commit123"
    assert cache.repos["newrepo"].finding_count == 3
    assert cache.repos["newrepo"].workflows_checked == ["ci.yml", "deploy.yml"]


def test_save_cache_writes_atomic():
    with patch("pathlib.Path.write_text") as mock_write:
        with patch("pathlib.Path.rename"):
            cache = OrgCache(
                org="testorg",
                last_full_scan=datetime.now(timezone.utc),
                repos={},
            )
            save_cache("testorg", cache)
            assert mock_write.called
