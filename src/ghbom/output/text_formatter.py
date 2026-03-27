from ghbom.models import ScanResult


def format_text(result: ScanResult) -> str:
    lines = []
    lines.append(f"ghbom scan results for org: {result.org}")
    lines.append(f"Scanned at: {result.scanned_at.isoformat()}")
    lines.append(f"Repos scanned: {result.total_repos_scanned}")
    lines.append(f"Repos skipped: {result.skipped_count}")
    lines.append(f"Total findings: {result.total_findings}")
    lines.append("")

    if not result.findings:
        lines.append("No compromised actions found.")
        return "\n".join(lines)

    for finding in result.findings:
        lines.append(
            f"[{finding.org}/{finding.repo}] {finding.workflow}: "
            f"action \"{finding.action}\" matched advisory {finding.advisory_id} "
            f"(severity: {finding.severity}, reference: {finding.reference})"
        )

    return "\n".join(lines)
