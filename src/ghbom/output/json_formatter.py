import json
from ghbom.models import ScanResult


def _datetime_serializer(obj):
    from datetime import datetime
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def format_json(result: ScanResult) -> str:
    output = {
        "org": result.org,
        "scanned_at": result.scanned_at,
        "total_repos_scanned": result.total_repos_scanned,
        "total_findings": result.total_findings,
        "skipped_count": result.skipped_count,
        "findings": [
            {
                "repo": f"{result.org}/{f.repo}",
                "workflow": f.workflow,
                "action": f.action,
                "advisory_id": f.advisory_id,
                "severity": f.severity,
                "reference": f.reference,
            }
            for f in result.findings
        ],
    }
    return json.dumps(output, indent=2, default=_datetime_serializer)
