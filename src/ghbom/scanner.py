from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from ghbom import advisory_db
from ghbom.cache import (
    load_cache,
    save_cache,
    should_skip_repo,
    update_repo_entry,
)
from ghbom.clone_manager import CloneManager, CloneError
from ghbom.models import Finding, OrgCache, Repo, ScanOptions, ScanResult
from ghbom.rate_limiter import RateLimiter, RateLimitError
from ghbom.repo_enumerator import enumerate_repos, RepoEnumerationError
from ghbom.workflow_parser import parse_workflows, WorkflowParseError


console = Console()


def _get_auth_token() -> str:
    import subprocess
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()
    except FileNotFoundError:
        raise Exception("gh CLI is not installed")
    except subprocess.CalledProcessError:
        raise Exception("gh CLI is not authenticated")


def _scan_single_repo(
    repo: Repo,
    org: str,
    token: str,
    rate_limiter: RateLimiter,
    cache: Optional[OrgCache],
    progress_callback: Optional[Callable[[str], None]] = None,
) -> tuple[list[Finding], int]:
    findings = []

    if progress_callback:
        progress_callback(repo.name)

    try:
        current_commit = ""
        with CloneManager() as clone_mgr:
            clone_path = clone_mgr.clone(org, repo.name, repo.clone_url, repo.default_branch)
            current_commit = clone_mgr.get_commit(org, repo.name)

            if should_skip_repo(cache, repo.name, current_commit):
                return [], 1

            rate_limiter.acquire()

            workflows = parse_workflows(clone_path)
            workflows_checked = [w.path.name for w in workflows]

            for workflow in workflows:
                for step in workflow.steps:
                    if step.action:
                        matches = advisory_db.match_action(step.action)
                        for advisory in matches:
                            findings.append(Finding(
                                org=org,
                                repo=repo.name,
                                workflow=str(workflow.path),
                                action=step.action,
                                advisory_id=advisory["id"],
                                severity=advisory["severity"],
                                reference=advisory["reference"],
                            ))

            return findings, 0

    except CloneError as e:
        console.print(f"[yellow]Clone failed for {org}/{repo.name}: {e}[/yellow]")
        return findings, 0
    except WorkflowParseError as e:
        console.print(f"[yellow]Parse error for {org}/{repo.name}: {e}[/yellow]")
        return findings, 0
    except RateLimitError as e:
        console.print(f"[red]Rate limit error: {e}[/red]")
        raise
    except Exception as e:
        console.print(f"[yellow]Error scanning {org}/{repo.name}: {e}[/yellow]")
        return findings, 0


class Scanner:
    def scan(self, org: str, options: ScanOptions) -> ScanResult:
        rate_limiter = RateLimiter()
        cache = None

        if options.skip_existing:
            cache = load_cache(org)

        console.print(f"[bold]Scanning GitHub org:[/bold] {org}")
        console.print(f"[bold]Concurrency:[/bold] {options.concurrency}")

        try:
            repos = enumerate_repos(org, rate_limiter)
        except RepoEnumerationError as e:
            console.print(f"[red]Error: {e}[/red]")
            raise SystemExit(1)
        except Exception as e:
            console.print(f"[red]Error enumerating repos: {e}[/red]")
            raise SystemExit(1)

        console.print(f"[bold]Found {len(repos)} repositories[/bold]")

        if not options.skip_existing:
            cache = OrgCache(
                org=org,
                last_full_scan=datetime.now(timezone.utc),
                repos={},
            )

        token = _get_auth_token()
        findings: list[Finding] = []
        skipped_count = 0
        scanned_count = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("[cyan]Scanning repos...", total=len(repos))

            with ThreadPoolExecutor(max_workers=options.concurrency) as executor:
                future_to_repo = {
                    executor.submit(
                        _scan_single_repo,
                        repo,
                        org,
                        token,
                        rate_limiter,
                        cache,
                        lambda name: progress.update(task, description=f"[cyan]Scanning {name}..."),
                    ): repo
                    for repo in repos
                }

                for future in as_completed(future_to_repo):
                    repo = future_to_repo[future]
                    try:
                        repo_findings, skipped = future.result()
                        findings.extend(repo_findings)
                        if skipped:
                            skipped_count += 1
                        else:
                            scanned_count += 1
                            if cache is not None:
                                try:
                                    with CloneManager() as clone_mgr:
                                        clone_path = clone_mgr.clone(org, repo.name, repo.clone_url, repo.default_branch)
                                        commit = clone_mgr.get_commit(org, repo.name)
                                    workflows = parse_workflows(clone_path)
                                    workflows_checked = [w.path.name for w in workflows]
                                    update_repo_entry(
                                        cache,
                                        repo.name,
                                        commit,
                                        len(repo_findings),
                                        workflows_checked,
                                    )
                                    save_cache(org, cache)
                                except Exception:
                                    pass
                    except Exception as e:
                        console.print(f"[yellow]Error processing {repo.name}: {e}[/yellow]")
                    finally:
                        progress.advance(task)

        return ScanResult(
            org=org,
            scanned_at=datetime.now(timezone.utc),
            total_repos_scanned=scanned_count,
            total_findings=len(findings),
            findings=findings,
            skipped_count=skipped_count,
        )
