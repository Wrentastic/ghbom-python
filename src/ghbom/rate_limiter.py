import subprocess
import time
from dataclasses import dataclass


class RateLimitError(Exception):
    pass


class GhCliNotFoundError(Exception):
    pass


class GhCliNotAuthenticatedError(Exception):
    pass


@dataclass
class RateLimitStatus:
    remaining: int
    limit: int
    reset_timestamp: float


class RateLimiter:
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries

    def check(self) -> RateLimitStatus:
        try:
            result = subprocess.run(
                ["gh", "api", "rate_limit"],
                capture_output=True,
                text=True,
                check=True,
            )
        except FileNotFoundError:
            raise GhCliNotFoundError("gh CLI is not installed. Install it from https://cli.github.com")
        except subprocess.CalledProcessError as e:
            if e.returncode == 4:
                raise GhCliNotAuthenticatedError("gh CLI is not authenticated. Run 'gh auth login' first.")
            raise

        import json
        data = json.loads(result.stdout)
        core = data.get("resources", {}).get("core", {})
        return RateLimitStatus(
            remaining=core.get("remaining", 0),
            limit=core.get("limit", 0),
            reset_timestamp=core.get("reset", 0),
        )

    def acquire(self) -> None:
        for attempt in range(self.max_retries + 1):
            status = self.check()
            if status.remaining > 10:
                return

            if attempt == self.max_retries:
                reset_time = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(status.reset_timestamp))
                raise RateLimitError(f"Rate limit exhausted. Reset at {reset_time}")

            sleep_seconds = max(1, status.reset_timestamp - time.time() + 1)
            time.sleep(sleep_seconds)

    def wait_if_needed(self, retry_count: int = 0) -> None:
        base_delay = min(2 ** retry_count, 60)
        time.sleep(base_delay)
