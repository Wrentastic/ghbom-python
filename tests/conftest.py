import pytest
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import MagicMock

from ghbom.models import (
    Finding,
    OrgCache,
    RepoCacheEntry,
    Repo,
    ScanResult,
    ScanOptions,
    Workflow,
    WorkflowStep,
)


@pytest.fixture
def fixtures_dir():
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def workflows_dir(fixtures_dir):
    return fixtures_dir / "workflows"


@pytest.fixture
def sample_workflow_yml(workflows_dir):
    return workflows_dir / "ci.yml"


@pytest.fixture
def sample_advisories():
    return [
        {
            "id": "TEST-001",
            "action_pattern": "actions/checkout@v2",
            "severity": "critical",
            "description": "Test advisory",
            "reference": "https://example.com/TEST-001",
        },
        {
            "id": "TEST-002",
            "action_pattern": "actions/setup-python@v1",
            "severity": "high",
            "description": "Test advisory",
            "reference": "https://example.com/TEST-002",
        },
        {
            "id": "TEST-003",
            "action_pattern": "/actions/checkout@.*/",
            "severity": "medium",
            "description": "Regex pattern test",
            "reference": "https://example.com/TEST-003",
        },
    ]


@pytest.fixture
def sample_findings():
    return [
        Finding(
            org="testorg",
            repo="testrepo",
            workflow=".github/workflows/ci.yml",
            action="actions/checkout@v2",
            advisory_id="TEST-001",
            severity="critical",
            reference="https://example.com/TEST-001",
        ),
        Finding(
            org="testorg",
            repo="testrepo",
            workflow=".github/workflows/ci.yml",
            action="actions/setup-python@v1",
            advisory_id="TEST-002",
            severity="high",
            reference="https://example.com/TEST-002",
        ),
    ]


@pytest.fixture
def sample_scan_result(sample_findings):
    return ScanResult(
        org="testorg",
        scanned_at=datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc),
        total_repos_scanned=5,
        total_findings=2,
        findings=sample_findings,
        skipped_count=1,
    )


@pytest.fixture
def empty_scan_result():
    return ScanResult(
        org="testorg",
        scanned_at=datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc),
        total_repos_scanned=5,
        total_findings=0,
        findings=[],
        skipped_count=0,
    )


@pytest.fixture
def mock_rate_limiter():
    limiter = MagicMock()
    limiter.acquire = MagicMock()
    limiter.check = MagicMock()
    return limiter


@pytest.fixture
def sample_repo():
    return Repo(
        name="testrepo",
        default_branch="main",
        clone_url="https://github.com/testorg/testrepo.git",
        is_private=False,
    )


@pytest.fixture
def sample_cache():
    return OrgCache(
        org="testorg",
        last_full_scan=datetime(2026, 3, 27, 10, 0, 0, tzinfo=timezone.utc),
        repos={
            "oldrepo": RepoCacheEntry(
                last_scanned=datetime(2026, 3, 27, 10, 0, 0, tzinfo=timezone.utc),
                commit="abc123",
                finding_count=0,
                workflows_checked=["ci.yml"],
            ),
        },
    )


@pytest.fixture
def scan_options():
    return ScanOptions(
        concurrency=3,
        format="text",
        output=None,
        skip_existing=False,
    )
