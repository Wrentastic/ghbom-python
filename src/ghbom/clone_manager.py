import tempfile
from pathlib import Path

from git import Repo
from git.exc import GitCommandError


class CloneError(Exception):
    pass


class CloneManager:
    def __init__(self):
        self._temp_dir: tempfile.TemporaryDirectory | None = None
        self._clone_paths: dict[str, Path] = {}

    def clone(self, org: str, repo: str, clone_url: str, default_branch: str) -> Path:
        if self._temp_dir is None:
            self._temp_dir = tempfile.TemporaryDirectory()
        temp_root = Path(self._temp_dir.name)

        clone_path = temp_root / org / repo
        clone_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            Repo.clone_from(
                clone_url,
                clone_path,
                depth=1,
                branch=default_branch,
                single_branch=True,
            )
        except GitCommandError as e:
            raise CloneError(f"Failed to clone {org}/{repo}: {e}")

        self._clone_paths[f"{org}/{repo}"] = clone_path
        return clone_path

    def get_commit(self, org: str, repo: str) -> str:
        clone_path = self._clone_paths.get(f"{org}/{repo}")
        if clone_path is None:
            raise CloneError(f"Repo {org}/{repo} not cloned")
        r = Repo(clone_path)
        return r.head.commit.hexsha

    def cleanup(self) -> None:
        if self._temp_dir is not None:
            self._temp_dir.cleanup()
            self._temp_dir = None
        self._clone_paths.clear()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
        return False
