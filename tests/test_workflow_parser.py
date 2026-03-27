import pytest
from pathlib import Path

from ghbom.workflow_parser import parse_workflows, WorkflowParseError, Workflow, WorkflowStep


def test_parse_workflows_finds_ci_workflow(fixtures_dir):
    workflows = parse_workflows(fixtures_dir)
    assert len(workflows) >= 1
    ci_wf = next((w for w in workflows if w.path.name == "ci.yml"), None)
    assert ci_wf is not None


def test_parse_workflows_extracts_actions(fixtures_dir):
    workflows = parse_workflows(fixtures_dir)
    ci_wf = next((w for w in workflows if w.path.name == "ci.yml"), None)
    assert ci_wf is not None
    actions = [s.action for s in ci_wf.steps if s.action]
    assert "actions/checkout@v2" in actions
    assert "actions/setup-python@v1" in actions


def test_parse_workflows_handles_no_workflows_dir(tmp_path):
    workflows = parse_workflows(tmp_path)
    assert workflows == []


def test_parse_workflows_handles_empty_workflow(fixtures_dir):
    workflows = parse_workflows(fixtures_dir)
    empty_wf = next((w for w in workflows if w.path.name == "empty.yml"), None)
    assert empty_wf is None or all(s.action is None for s in empty_wf.steps)


def test_workflow_step_name_extracted(fixtures_dir):
    workflows = parse_workflows(fixtures_dir)
    ci_wf = next((w for w in workflows if w.path.name == "ci.yml"), None)
    assert ci_wf is not None
    checkout_step = next((s for s in ci_wf.steps if s.action == "actions/checkout@v2"), None)
    assert checkout_step is not None
    assert checkout_step.name == "Checkout code"


def test_parse_workflows_multiple_documents(fixtures_dir):
    workflows = parse_workflows(fixtures_dir)
    deploy_wf = next((w for w in workflows if w.path.name == "deploy.yml"), None)
    assert deploy_wf is not None
    actions = [s.action for s in deploy_wf.steps if s.action]
    assert "actions/checkout@v4" in actions
