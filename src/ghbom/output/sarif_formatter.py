import json
import uuid
from ghbom.models import ScanResult


_SEVERITY_MAP = {
    "critical": "error",
    "high": "error",
    "medium": "warning",
    "low": "note",
}


def format_sarif(result: ScanResult, db_version: str) -> str:
    run_id = str(uuid.uuid4())

    rules = {}
    results = []

    for finding in result.findings:
        rule_id = finding.advisory_id
        if rule_id not in rules:
            rules[rule_id] = {
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {
                    "text": f"Compromised action: {finding.action}",
                },
                "fullDescription": {
                    "text": f"Action '{finding.action}' matched advisory {rule_id}",
                },
                "help": {
                    "text": f"Reference: {finding.reference}",
                    "markdown": f"**{rule_id}**\n\n{finding.reference}",
                },
                "properties": {
                    "severity": finding.severity,
                    "tags": ["ghbom", "supply-chain", "compromised-action"],
                },
            }

        level = _SEVERITY_MAP.get(finding.severity, "warning")
        results.append({
            "ruleId": rule_id,
            "ruleIndex": list(rules.keys()).index(rule_id),
            "level": level,
            "message": {
                "text": f"Repository '{result.org}/{finding.repo}' uses compromised action '{finding.action}' in workflow '{finding.workflow}'",
            },
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {
                        "uri": f"{result.org}/{finding.repo}/{finding.workflow}",
                    },
                },
            }],
        })

    sarif = {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "ghbom",
                    "version": "0.1.0",
                    "informationUri": "https://github.com/Wrentastic/ghbom-python",
                    "rules": list(rules.values()),
                    "toolVersion": db_version,
                },
            },
            "results": results,
            "properties": {
                "org": result.org,
                "scannedAt": result.scanned_at.isoformat(),
                "totalReposScanned": result.total_repos_scanned,
                "skippedCount": result.skipped_count,
            },
        }],
    }

    return json.dumps(sarif, indent=2)
