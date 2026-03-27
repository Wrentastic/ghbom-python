import json
import subprocess
from dataclasses import dataclass

from ghbom.rate_limiter import RateLimiter, GhCliNotFoundError, GhCliNotAuthenticatedError


class RepoEnumerationError(Exception):
    pass


@dataclass
class Repo:
    name: str
    default_branch: str
    clone_url: str
    is_private: bool


def enumerate_repos(org: str, rate_limiter: RateLimiter) -> list[Repo]:
    try:
        rate_limiter.acquire()
    except Exception:
        pass

    repos = []
    per_page = 100
    page = 0

    while True:
        try:
            result = subprocess.run(
                [
                    "gh", "repo", "list", org,
                    "--limit", str(per_page),
                    "--json", "name,defaultBranchRef,url,isPrivate",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
        except FileNotFoundError:
            raise GhCliNotFoundError("gh CLI is not installed. Install it from https://cli.github.com")
        except subprocess.CalledProcessError as e:
            if "Could not resolve to a node" in e.stderr or "not found" in e.stderr.lower():
                raise RepoEnumerationError(f"Organization '{org}' not found or not accessible.")
            if e.returncode == 4:
                raise GhCliNotAuthenticatedError("gh CLI is not authenticated. Run 'gh auth login' first.")
            raise RepoEnumerationError(f"gh repo list failed: {e.stderr}")

        data = json.loads(result.stdout)
        if not data:
            break

        for repo_data in data:
            repos.append(Repo(
                name=repo_data["name"],
                default_branch=repo_data.get("defaultBranchRef", {}).get("name", "main"),
                clone_url=repo_data["url"],
                is_private=repo_data["isPrivate"],
            ))

        if len(data) < per_page:
            break
        page += 1

    return repos
