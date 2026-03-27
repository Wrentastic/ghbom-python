from pathlib import Path
from typing import Optional

import yaml

from ghbom.models import Workflow, WorkflowStep


class WorkflowParseError(Exception):
    pass


def parse_workflows(repo_path: Path) -> list[Workflow]:
    workflows_dir = repo_path / ".github" / "workflows"
    if not workflows_dir.exists():
        return []

    workflows = []
    for yml_file in workflows_dir.glob("*.yml"):
        workflows.extend(_parse_file(yml_file))
    for yaml_file in workflows_dir.glob("*.yaml"):
        workflows.extend(_parse_file(yaml_file))

    return workflows


def _parse_file(path: Path) -> list[Workflow]:
    try:
        content = path.read_text()
        docs = list(yaml.safe_load_all(content))
    except yaml.YAMLError as e:
        raise WorkflowParseError(f"Failed to parse {path}: {e}")

    workflows = []
    for doc in docs:
        if doc is None:
            continue
        if not isinstance(doc, dict):
            continue
        jobs = doc.get("jobs", {})
        if not isinstance(jobs, dict):
            continue

        steps = []
        for job_name, job_data in jobs.items():
            if not isinstance(job_data, dict):
                continue
            job_steps = job_data.get("steps", [])
            if not isinstance(job_steps, list):
                continue
            for step in job_steps:
                if not isinstance(step, dict):
                    continue
                if "uses" in step:
                    steps.append(WorkflowStep(
                        name=step.get("name"),
                        action=step.get("uses"),
                    ))

        if steps:
            workflows.append(Workflow(path=path, steps=steps))

    return workflows
