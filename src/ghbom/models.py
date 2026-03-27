from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class Advisory:
    id: str
    action_pattern: str
    severity: str
    description: str
    reference: str


@dataclass
class Finding:
    org: str
    repo: str
    workflow: str
    action: str
    advisory_id: str
    severity: str
    reference: str


@dataclass
class RepoCacheEntry:
    last_scanned: datetime
    commit: str
    finding_count: int
    workflows_checked: list[str]


@dataclass
class OrgCache:
    org: str
    last_full_scan: datetime
    repos: dict[str, RepoCacheEntry] = field(default_factory=dict)


@dataclass
class ScanResult:
    org: str
    scanned_at: datetime
    total_repos_scanned: int
    total_findings: int
    findings: list[Finding]
    skipped_count: int = 0


@dataclass
class Repo:
    name: str
    default_branch: str
    clone_url: str
    is_private: bool


@dataclass
class WorkflowStep:
    name: Optional[str]
    action: Optional[str]


@dataclass
class Workflow:
    path: Path
    steps: list[WorkflowStep]


@dataclass
class ScanOptions:
    concurrency: int = 3
    format: str = "text"
    output: Optional[Path] = None
    skip_existing: bool = False
