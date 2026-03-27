import pytest
from unittest.mock import patch, MagicMock
import importlib

from ghbom import advisory_db


def test_match_action_exact_match(sample_advisories):
    with patch.object(advisory_db, '_db', None):
        advisory_db._db = sample_advisories
        matches = advisory_db.match_action("actions/checkout@v2")
        assert len(matches) == 2
        ids = {m["id"] for m in matches}
        assert "TEST-001" in ids


def test_match_action_no_match(sample_advisories):
    with patch.object(advisory_db, '_db', None):
        advisory_db._db = sample_advisories
        matches = advisory_db.match_action("actions/cache@v3")
        assert len(matches) == 0


def test_match_action_regex_pattern(sample_advisories):
    with patch.object(advisory_db, '_db', None):
        advisory_db._db = sample_advisories
        matches = advisory_db.match_action("actions/checkout@v4")
        assert any(m["id"] == "TEST-003" for m in matches)


def test_match_action_fnmatch_pattern(sample_advisories):
    with patch.object(advisory_db, '_db', None):
        advisory_db._db = [
            {
                "id": "WILDCARD-001",
                "action_pattern": "actions/*@v1",
                "severity": "medium",
                "description": "Wildcard test",
                "reference": "https://example.com/WILDCARD-001",
            }
        ]
        matches = advisory_db.match_action("actions/setup@v1")
        assert len(matches) == 1
        assert matches[0]["id"] == "WILDCARD-001"


def test_get_advisory_db_version():
    version = advisory_db.get_advisory_db_version()
    assert version is not None
    assert isinstance(version, str)


def test_match_action_case_sensitivity(sample_advisories):
    with patch.object(advisory_db, '_db', None):
        advisory_db._db = sample_advisories
        matches = advisory_db.match_action("ACTIONS/CHECKOUT@v2")
        assert len(matches) == 0


def test_load_db_invalid_json():
    with patch('importlib.resources.read_text', return_value="not json"):
        with patch.object(advisory_db, '_db', None):
            advisory_db._db = None
            try:
                importlib.reload(advisory_db)
                advisory_db._load_db()
                assert False, "Expected AdvisoryDatabaseError"
            except advisory_db.AdvisoryDatabaseError:
                pass
            finally:
                importlib.reload(advisory_db)
