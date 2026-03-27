import pytest
import json
from ghbom.output.text_formatter import format_text
from ghbom.output.json_formatter import format_json
from ghbom.output.sarif_formatter import format_sarif
from ghbom.models import Finding, ScanResult
from datetime import datetime, timezone


def test_text_formatter_empty(empty_scan_result):
    output = format_text(empty_scan_result)
    assert "No compromised actions found" in output
    assert "testorg" in output


def test_text_formatter_with_findings(sample_scan_result):
    output = format_text(sample_scan_result)
    assert "testorg" in output
    assert "actions/checkout@v2" in output
    assert "TEST-001" in output


def test_json_formatter_empty(empty_scan_result):
    output = format_json(empty_scan_result)
    data = json.loads(output)
    assert data["org"] == "testorg"
    assert data["total_findings"] == 0
    assert data["findings"] == []


def test_json_formatter_with_findings(sample_scan_result):
    output = format_json(sample_scan_result)
    data = json.loads(output)
    assert data["org"] == "testorg"
    assert data["total_findings"] == 2
    assert len(data["findings"]) == 2
    assert data["findings"][0]["action"] == "actions/checkout@v2"


def test_sarif_formatter_empty(empty_scan_result):
    output = format_sarif(empty_scan_result, "2026-03-27")
    data = json.loads(output)
    assert data["version"] == "2.1.0"
    assert data["runs"][0]["tool"]["driver"]["name"] == "ghbom"
    assert data["runs"][0]["results"] == []


def test_sarif_formatter_with_findings(sample_scan_result):
    output = format_sarif(sample_scan_result, "2026-03-27")
    data = json.loads(output)
    assert data["version"] == "2.1.0"
    driver = data["runs"][0]["tool"]["driver"]
    assert driver["name"] == "ghbom"
    assert driver["version"] == "0.1.0"
    assert driver["toolVersion"] == "2026-03-27"
    results = data["runs"][0]["results"]
    assert len(results) == 2


def test_sarif_severity_mapping():
    from ghbom.models import ScanResult
    result = ScanResult(
        org="testorg",
        scanned_at=datetime.now(timezone.utc),
        total_repos_scanned=1,
        total_findings=4,
        findings=[
            Finding("testorg", "repo", "wf.yml", "act@v1", "S1", "critical", "ref"),
            Finding("testorg", "repo", "wf.yml", "act@v2", "S2", "high", "ref"),
            Finding("testorg", "repo", "wf.yml", "act@v3", "S3", "medium", "ref"),
            Finding("testorg", "repo", "wf.yml", "act@v4", "S4", "low", "ref"),
        ],
    )
    output = format_sarif(result, "v1")
    data = json.loads(output)
    results = data["runs"][0]["results"]
    levels = {r["ruleId"]: r["level"] for r in results}
    assert levels["S1"] == "error"
    assert levels["S2"] == "error"
    assert levels["S3"] == "warning"
    assert levels["S4"] == "note"
