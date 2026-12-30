"""Static contracts are not proof that hosted tools have executed successfully."""

import ast
import json
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parents[2]
QUALIFIED_PYTHON = "3.15.2"
WORKFLOWS = (
    "engineering.yml",
    "community-standards.yml",
    "engineering-deep.yml",
    "release-candidate.yml",
    "dependency-lock.yml",
    "linux-audit.yml",
    "package-portability.yml",
    "scientific-reproduction.yml",
    "advisory-types.yml",
    "repository-health.yml",
    "opengrep-qodana.yml",
)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_new_workflows_are_pinned_read_only_and_bounded(name) -> None:
    data = yaml.load(
        (ROOT / ".github/workflows" / name).read_text(),
        Loader=yaml.BaseLoader,
    )
    assert "pull_request_target" not in data["on"]
    assert data["permissions"] == {"contents": "read"}
    assert data["concurrency"]["group"]
    for job in data["jobs"].values():
        assert 0 < int(job["timeout-minutes"]) <= 60
        assert "continue-on-error" not in job
        for step in job["steps"]:
            assert "continue-on-error" not in step
            if "uses" in step:
                assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}", step["uses"])
                if step["uses"].startswith("actions/checkout@"):
                    assert step["with"]["persist-credentials"] == "false"
            assert "pull_request.title" not in step.get("run", "")
            assert "secrets." not in step.get("run", "")


def test_context_profiles_are_schema_valid_and_bounded() -> None:
    schema = json.loads((ROOT / "engineering/context.schema.json").read_text())
    profiles = list((ROOT / "engineering/context").glob("*.json"))
    assert len(profiles) >= 3
    for path in profiles:
        cfg = json.loads(path.read_text())
        Draft202012Validator(schema).validate(cfg)
        assert cfg["max_bytes"] <= 100000
        assert cfg["paths"][0] == "AGENTS.md"
        assert "docs/WORKSTREAM_SYNC.md" in cfg["paths"]
        assert not any(x.startswith("outputs/") for x in cfg["paths"])


def test_conductor_is_upstream_pinned_not_copied() -> None:
    metadata = json.loads((ROOT / "engineering/upstream-pins.json").read_text())
    pin = metadata["conductor"]
    assert re.fullmatch(r"[0-9a-f]{40}", pin["commit"])
    assert pin["url"] == "https://github.com/gemini-cli-extensions/conductor.git"
    modules = (ROOT / ".gitmodules").read_text()
    assert pin["url"] in modules
    assert "vendor/conductor" in modules


def test_newest_ecosystem_is_a_separate_canary_not_a_reference_overwrite() -> None:
    code = (ROOT / "noxfile.py").read_text()
    tree = ast.parse(code)
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert {
        "tests",
        "quality",
        "strict_all",
        "reproduce",
        "security",
        "lock",
        "package",
        "mutation",
        "profile",
        "canary",
    } <= names
    assert "session.python" not in code
    assert "source-only" in code
    assert "require-hashes" in code
    assert "--no-build-isolation" in code
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert config["project"]["requires-python"] == ">=3.15.2,<3.16"
    assert config["project"]["dependencies"] == ["numpy==2.5.5", "scipy==1.18.1"]
    reference = (ROOT / "engineering/reference-requirements.txt").read_text().splitlines()
    runtime = (ROOT / "engineering/requirements.lock").read_text().splitlines()
    for pin in config["project"]["dependencies"]:
        assert pin in reference
        assert any(line.split()[:1] == [pin] for line in runtime)
    assert "sys.version_info[:3] == (3, 15, 2)" in code
    strict = ast.parse(code)
    strict_session = next(n for n in strict.body if isinstance(n, ast.FunctionDef) and n.name == "strict_all")
    strict_source = ast.unparse(strict_session)
    assert "'engineering/ruff.toml'" in strict_source
    lint = tomllib.loads((ROOT / "ruff.toml").read_text())
    assert lint["target-version"] == "py315"
    assert "CPY001" in lint["lint"]["ignore"]
    for profile in ["basedpyright.json", "basedpyright-all.json"]:
        checker = json.loads((ROOT / "engineering" / profile).read_text())
        assert checker["pythonVersion"] == "3.15"
    all_checker = json.loads((ROOT / "engineering/basedpyright-all.json").read_text())
    assert all_checker["extraPaths"] == ["../src", "../scripts"]


def test_renovate_does_not_automerge_scientific_changes() -> None:
    data = json.loads((ROOT / "renovate.json").read_text())
    assert data["automerge"] is False
    assert "helpers:pinGitHubActionDigests" in data["extends"]
    assert data["minimumReleaseAge"]


def test_release_requires_reviewed_lock_and_is_not_public_publication() -> None:
    text = (ROOT / ".github/workflows/release-candidate.yml").read_text()
    assert "workflow_dispatch" in text
    assert "engineering/requirements.lock" in text
    assert "id-token: write" not in text
    assert "pypa/gh-action-pypi-publish" not in text
    assert "git push" not in text


def test_development_python_is_supported_by_the_project() -> None:
    """A development patch update must remain within the published Python range."""
    version = (ROOT / ".python-version").read_text().strip()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert version in SpecifierSet(project["requires-python"])


@pytest.mark.parametrize("name", ["lineage-verifier.yml", "longitudinal.yml"])
def test_setup_python_uses_the_qualified_repository_interpreter(name: str) -> None:
    workflow = yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)
    inputs = [
        step["with"]["python-version"]
        for job in workflow["jobs"].values()
        for step in job.get("steps", [])
        if step.get("uses", "").startswith("actions/setup-python@")
    ]
    assert inputs
    assert all(value == QUALIFIED_PYTHON for value in inputs)


def test_renovate_requires_qualification_for_the_python_version_file() -> None:
    rules = json.loads((ROOT / "renovate.json").read_text())["packageRules"]
    rule = next(r for r in rules if r.get("matchManagers") == ["pyenv"])
    assert rule["matchFileNames"] == [".python-version"]
    assert rule["matchPackageNames"] == ["python"]
    assert rule["automerge"] is False
    assert rule["dependencyDashboardApproval"] is True


def test_voiage_31_pyarrow_compatibility() -> None:
    """Renovate caps proposals while the published provider requires Arrow 26."""
    data = json.loads((ROOT / "renovate.json").read_text())
    (rule,) = (r for r in data["packageRules"] if r.get("matchPackageNames") == ["pyarrow"])
    assert rule["allowedVersions"] == "<27"
    assert "matchFileNames" not in rule
    assert rule.get("automerge", data["automerge"]) is False
    inputs = (ROOT / "engineering/voiage.in").read_text().splitlines()
    assert "voiage==3.1.0" in inputs
    pin = next(line for line in inputs if line.startswith("pyarrow=="))
    assert pin.startswith("pyarrow==26.")
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert pin in project["project"]["optional-dependencies"]["interchange"]
    for name in (
        "reference-requirements.txt",
        "ecosystem.in",
        "voiage-published-requirements.in",
        "voiage-published-requirements.txt",
    ):
        lines = (ROOT / "engineering" / name).read_text().splitlines()
        assert any(line.split()[:1] == [pin] for line in lines), name


def test_renovate_covers_profile_inputs_and_keeps_review_gates() -> None:
    data = json.loads((ROOT / "renovate.json").read_text())
    assert data["enabled"] is True
    assert data["dependencyDashboard"]["enabled"] is True
    patterns = data["pip_requirements"]["managerFilePatterns"]
    profiles = ["requirements", "audit", "voiage", "ecosystem"]
    for profile in profiles:
        path = f"engineering/{profile}.in"
        assert any(re.search(pattern[1:-1], path) for pattern in patterns)
    assert not any(re.search(pattern[1:-1], "conductor/archive/example.in") for pattern in patterns)
    assert not (ROOT / ".github/dependabot.yml").exists()
    assert not (ROOT / ".github/dependabot.yaml").exists()
    assert data["automerge"] is False
    assert all(rule.get("automerge") is not True for rule in data["packageRules"])
    assert any(
        {"polars", "pyarrow", "patito", "msgspec"} <= set(rule.get("matchPackageNames", []))
        for rule in data["packageRules"]
    )
    assert any(
        set(rule.get("matchPackageNames", [])) == {"jax", "jaxlib"} and rule.get("groupName")
        for rule in data["packageRules"]
    )


def test_dependency_lock_candidates_cover_all_qualified_profiles() -> None:
    data = yaml.load(
        (ROOT / ".github/workflows/dependency-lock.yml").read_text(),
        Loader=yaml.BaseLoader,
    )
    job = data["jobs"]["resolve"]
    assert set(job["strategy"]["matrix"]["profile"]) == {"runtime", "audit", "voiage", "ecosystem"}
    assert data["permissions"] == {"contents": "read"}
    assert set(data["on"]) == {"workflow_dispatch"}
    assert any("scripts/lock_receipt.py generate" in step.get("run", "") for step in job["steps"])


def test_lock_candidates_use_selected_repo_local_python() -> None:
    data = yaml.load(
        (ROOT / ".github/workflows/dependency-lock.yml").read_text(),
        Loader=yaml.BaseLoader,
    )
    run = next(
        step["run"]
        for step in data["jobs"]["resolve"]["steps"]
        if "scripts/lock_receipt.py generate" in step.get("run", "")
    )
    assert "uv venv --python 3.15.2 .venv-lock" in run
    assert run.count(".venv-lock/bin/python") == 3
    assert "scripts/run_bounded.py --max-rss-mib 4096 --timeout 900" in run
    assert "assert sys.version_info[:3] == (3, 15, 2)" in run
    assert re.search(r"(?m)^\s*python(?:3)?\s", run) is None


def assert_advisory_job_guards(data) -> None:
    assert set(data["on"]) == {"push", "workflow_dispatch"}
    job = data["jobs"]["advisory"]
    assert job["strategy"]["matrix"]["os"] == ["macos-latest", "ubuntu-latest", "ubuntu-24.04-arm"]
    commands = [step.get("run", "") for step in job["steps"]]
    assert any("assert sys.version_info[:3] == (3, 15, 2)" in command for command in commands)
    assert any(
        "scripts/run_bounded.py --max-rss-mib 4096 --timeout 2400" in c and "-s advisory_types" in c
        for c in commands
    )
    assert any("scripts/install_security_tools.sh" in command for command in commands)
    assert any("scripts/publication_boundary.py export --source outputs/advisory" in c for c in commands)
    assert all("-s reproduce" not in c and "-s tests" not in c for c in commands)


def assert_offline_security_caller_contract(data) -> None:
    """Keep the opt-in unqualified reusable security caller narrow and explicit."""
    assert set(data) == {"name", "on", "permissions", "jobs"}
    assert set(data["on"]) == {"push", "workflow_dispatch"}
    assert data["on"]["push"]["branches"] == ["main"]
    assert data["permissions"] == {"contents": "read"}
    assert set(data["jobs"]) == {"offline-ai-security"}
    job = data["jobs"]["offline-ai-security"]
    assert set(job) == {"uses", "permissions", "with"}
    assert job["uses"] == (
        "edithatogo/repository-standards/.github/workflows/reusable-ai-sec-pipeline.yml@"
        "36362fa872e4ce747266a6e795fcefa3dd343f67"
    )
    assert job["permissions"] == {"contents": "read"}
    assert job["with"] == {"enforce_ai": "false"}


def assert_merge_conflict_observer_contract(data, *, after_ci=False) -> None:
    """Allow only the reviewed read-only central observer, without consumer execution."""
    revision = "f94e23c96bc1a5804a15a0c13d718cc304c72c40"
    assert set(data) == {"name", "on", "permissions", "concurrency", "jobs"}
    if after_ci:
        assert data["name"] == "Merge conflict reconciliation after CI"
        assert data["on"] == {
            "workflow_run": {"workflows": ["Engineering qualification"], "types": ["completed"]}
        }
        guard = (
            "github.event_name == 'workflow_run' && "
            "github.event.workflow_run.name == 'Engineering qualification' && "
            "github.event.workflow_run.path == '.github/workflows/engineering.yml' && "
            "github.event.workflow_run.head_repository.id == github.event.repository.id && "
            "((github.event.workflow_run.event == 'push' && "
            "github.event.workflow_run.head_branch == 'main') || "
            "github.event.workflow_run.event == 'pull_request') && "
            "github.actor_id == github.event.workflow_run.actor.id && "
            "(github.event.workflow_run.actor.id == github.event.repository.owner.id || "
            "(github.event.workflow_run.actor.type == 'Bot' && "
            "github.event.workflow_run.actor.id == 29139614)) && "
            "(github.triggering_actor == github.actor || github.triggering_actor == github.repository_owner)"
        )
    else:
        assert data["name"] == "Merge conflict reconciliation"
        assert data["on"] == {
            "push": {"branches": ["main"]},
            "workflow_dispatch": "",
            "schedule": [{"cron": "23 3 * * *"}],
        }
        guard = (
            "github.actor == github.repository_owner && github.triggering_actor == github.repository_owner"
        )
    assert data["permissions"] == {"contents": "read", "pull-requests": "read"}
    assert data["concurrency"] == {
        "group": "merge-conflict-reconciliation",
        "cancel-in-progress": "false",
    }
    assert set(data["jobs"]) == {"reconcile"}
    job = data["jobs"]["reconcile"]
    assert set(job) == {"if", "uses", "with", "cache-mode"}
    assert job["cache-mode"] == "none"
    assert " ".join(job["if"].split()) == guard
    assert job["uses"] == (
        "edithatogo/repository-standards/.github/workflows/reusable-merge-conflict-reconcile.yml@" + revision
    )
    assert job["with"] == {"standards_revision": revision}


def assert_ci_observer_contract(data) -> None:
    assert_merge_conflict_observer_contract(data, after_ci=True)


def test_merge_conflict_observer_follows_active_engineering_name() -> None:
    workflows = ROOT / ".github/workflows"
    observer = yaml.load((workflows / "merge-conflict-ci.yml").read_text(), Loader=yaml.BaseLoader)
    engineering = yaml.load((workflows / "engineering.yml").read_text(), Loader=yaml.BaseLoader)
    assert_ci_observer_contract(observer)
    assert observer["on"]["workflow_run"]["workflows"] == [engineering["name"]]
    assert "pull_request" in engineering["on"]


@pytest.mark.parametrize("after_ci", [False, True])
@pytest.mark.parametrize(
    ("keys", "value"),
    [
        (("permissions", "contents"), "write"),
        (("permissions", "pull-requests"), "write"),
        (("permissions", "id-token"), "write"),
        (("concurrency", "cancel-in-progress"), "true"),
        (("concurrency", "group"), "${{ github.ref }}"),
        (("on", "push", "branches"), ["*"]),
        (("on", "pull_request_target"), {"types": ["opened"]}),
        (("on", "pull_request_target"), {"types": ["opened", "reopened", "synchronize", "edited"]}),
        (("on", "workflow_run", "workflows"), ["*"]),
        (("on", "workflow_run", "workflows"), ["Merge conflict reconciliation"]),
        (("jobs", "reconcile", "cache-mode"), "write"),
        (("on", "workflow_run", "types"), ["requested", "completed"]),
        (("on", "workflow_dispatch"), {"inputs": {"source": {"default": "main"}}}),
        (("on", "pull_request"), ""),
        (("jobs", "reconcile", "if"), "true"),
        (("jobs", "reconcile", "uses"), "owner/repo/.github/workflows/observer.yml@main"),
        (("jobs", "reconcile", "with", "standards_revision"), "main"),
        (("jobs", "reconcile", "with", "standards_revision"), "0" * 40),
        (("jobs", "reconcile", "with", "execute"), "true"),
        (("jobs", "reconcile", "secrets"), "inherit"),
        (("jobs", "reconcile", "permissions"), {"contents": "write"}),
        (("jobs", "reconcile", "steps"), [{"run": "python consumer.py"}]),
        (("jobs", "reconcile", "runs-on"), "ubuntu-latest"),
        (("jobs", "reconcile", "timeout-minutes"), "60"),
        (("jobs", "reconcile", "continue-on-error"), "true"),
        (("jobs", "consumer"), {"runs-on": "ubuntu-latest", "steps": []}),
    ],
)
def test_merge_conflict_observer_rejects_privilege_and_execution_drift(keys, value, after_ci) -> None:
    name = "merge-conflict-ci.yml" if after_ci else "merge-conflict-reconcile.yml"
    data = yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)
    assert_merge_conflict_observer_contract(data, after_ci=after_ci)
    target = data
    for key in keys[:-1]:
        target = target.setdefault(key, {})
    target[keys[-1]] = value
    with pytest.raises(AssertionError):
        assert_merge_conflict_observer_contract(data, after_ci=after_ci)


def assert_repository_health_job_guards(data) -> None:
    assert set(data["on"]) == {"push", "workflow_dispatch"}
    assert set(data["jobs"]) == {"alint", "repohealth"}
    for job in data["jobs"].values():
        assert job["runs-on"] == "ubuntu-26.04"
        assert job.get("permissions", data["permissions"]) == {"contents": "read"}
    lint_checkout, lint = data["jobs"]["alint"]["steps"]
    health_checkout, report = data["jobs"]["repohealth"]["steps"]
    assert lint_checkout["uses"].startswith("actions/checkout@")
    assert lint["uses"].startswith("asamarts/alint@")
    assert lint["with"]["config"] == ".alint.yml"
    assert health_checkout["uses"].startswith("actions/checkout@")
    assert health_checkout["with"]["fetch-depth"] == "0"
    command = report["run"]
    assert command.index("sha256sum --check") < command.index("tar -xzf")
    assert "--score-only" in command
    assert "GITHUB_STEP_SUMMARY" in command


def assert_hosted_push_branches(data, path) -> None:
    """Run automatic push checks on the default branch."""
    if "push" in data["on"]:
        assert data["on"]["push"]["branches"] == ["main"], path


def test_required_jobs_precede_engineering_follow_ups() -> None:
    """Run the five protected jobs on PRs and gate follow-ups within engineering."""
    workflows = ROOT / ".github/workflows"
    data = yaml.load((workflows / "engineering.yml").read_text(), Loader=yaml.BaseLoader)
    jobs = data["jobs"]
    required = {
        "boundary": "Public boundary and secret scanning",
        "codeql": "CodeQL Python and Actions",
        "tests": "Tests ${{ matrix.os }} Python ${{ matrix.python }}",
        "quality": "quality",
        "macos-qualification": "macOS Python 3.15.2 qualification",
    }
    assert jobs["tests"]["strategy"]["matrix"]["include"] == [{"os": "macos-latest", "python": "3.15.2"}]
    for name, job in jobs.items():
        if name in required:
            assert job["name"] == required[name]
            assert "needs" not in job
            assert "if" not in job
            assert "steps" in job
            continue
        assert set(job["needs"]) == required.keys()
        if name in {"qualification", "voiage_polars_candidate"}:
            assert job["if"] == "github.event_name != 'pull_request'"
        else:
            assert name in {"artifact_provenance", "dependency_submission"}
            assert job["if"] == (
                "github.event_name == 'workflow_dispatch' || "
                "(github.event_name == 'push' && github.ref == 'refs/heads/main')"
            )
    assert required.keys() <= jobs.keys()


def test_automatic_pull_request_workflows_are_limited_to_engineering() -> None:
    workflows = ROOT / ".github/workflows"
    for path in sorted(workflows.iterdir()):
        if path.suffix not in {".yml", ".yaml"}:
            continue
        data = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        assert "pull_request_target" not in data["on"]
        if path.name in {"merge-conflict-reconcile.yml", "merge-conflict-ci.yml"}:
            assert_merge_conflict_observer_contract(data, after_ci=path.name == "merge-conflict-ci.yml")
        assert ("pull_request" in data["on"]) == (path.name == "engineering.yml")
        assert_hosted_push_branches(data, path)


def test_main_voiage_suite_has_one_workflow_owner() -> None:
    workflows = ROOT / ".github/workflows"
    engineering = yaml.load((workflows / "engineering.yml").read_text(), Loader=yaml.BaseLoader)
    qualification = engineering["jobs"]["voiage_polars_candidate"]
    assert any(
        step.get("run", "").endswith("-s voiage_polars_candidate voiage_published")
        for step in qualification["steps"]
    )
    for name in ("ci.yml", "research-m3.yml"):
        data = yaml.load((workflows / name).read_text(), Loader=yaml.BaseLoader)
        assert all(
            "-s voiage" not in step.get("run", "") for job in data["jobs"].values() for step in job["steps"]
        ), name


def test_required_publication_job_scans_pull_requests_with_shared_privacy_action() -> None:
    workflows = ROOT / ".github/workflows"
    engineering = yaml.load((workflows / "engineering.yml").read_text(), Loader=yaml.BaseLoader)
    privacy = yaml.load((workflows / "privacy-secrets.yml").read_text(), Loader=yaml.BaseLoader)
    boundary = engineering["jobs"]["boundary"]
    assert boundary["runs-on"] == "ubuntu-26.04"
    checkout, scan = boundary["steps"][:2]
    assert checkout["with"] == {"fetch-depth": "0", "persist-credentials": "false", "submodules": "false"}
    assert scan["uses"] == privacy["jobs"]["privacy-and-secrets"]["steps"][1]["uses"]
    assert scan["if"] == "github.event_name == 'pull_request'"
    assert scan["with"] == {"profile": "repository"}


def assert_fair_metadata_job_guards(data) -> None:
    """Read-only FAIR metadata action, isolated from scientific runtime contracts."""
    assert set(data["on"]) == {"push", "workflow_dispatch"}
    assert data["permissions"] == {"contents": "read"}
    assert set(data["jobs"]) == {"fair-software"}
    job = data["jobs"]["fair-software"]
    assert job["runs-on"] == "ubuntu-latest"
    assert job["timeout-minutes"] == "10"
    assert len(job["steps"]) == 1
    step = job["steps"][0]
    assert step["continue-on-error"] == "true"
    assert step["uses"] == "fair-software/howfairis-github-action@4c11146488125aa6e1531184eed51d781bcd5871"
    assert step["with"]["MY_REPO_URL"] == "https://github.com/${{ github.repository }}"


def assert_community_metadata_job_guards(data) -> None:
    """Bound the shared file audit separately from native scientific qualification."""
    assert set(data) == {"name", "on", "permissions", "concurrency", "jobs"}
    assert set(data["on"]) == {"push", "merge_group", "workflow_dispatch"}
    assert not data["on"]["merge_group"]
    assert data["permissions"] == {"contents": "read"}
    assert data["concurrency"] == {
        "group": "community-standards-${{ github.ref }}",
        "cancel-in-progress": "true",
    }
    assert set(data["jobs"]) == {"community-standards"}
    job = data["jobs"]["community-standards"]
    assert set(job) == {"name", "runs-on", "timeout-minutes", "steps"}
    assert job["name"] == "community-standards"
    assert job["runs-on"] == "ubuntu-latest"
    assert job["timeout-minutes"] == "10"
    assert len(job["steps"]) == 1
    step = job["steps"][0]
    assert set(step) == {"name", "uses"}
    assert step["uses"] == (
        "edithatogo/repository-standards/.github/actions/community-standards@"
        "5b6741ac12f3720834ff8605eeb603fc15f7e683"
    )


@pytest.mark.parametrize(
    ("keys", "value"),
    [
        (("permissions", "contents"), "write"),
        (("concurrency", "cancel-in-progress"), "false"),
        (("on", "pull_request"), {"paths": ["README.md"]}),
        (("jobs", "community-standards", "if"), "false"),
        (("jobs", "community-standards", "continue-on-error"), "true"),
        (("jobs", "community-standards", "runs-on"), "self-hosted"),
        (("jobs", "community-standards", "timeout-minutes"), "60"),
        (("jobs", "community-standards", "steps", 0, "uses"), "owner/action@main"),
        (("jobs", "community-standards", "steps", 0, "run"), "python consumer.py"),
    ],
)
def test_community_metadata_guard_rejects_privilege_or_execution_drift(keys, value) -> None:
    data = yaml.load((ROOT / ".github/workflows/community-standards.yml").read_text(), Loader=yaml.BaseLoader)
    assert_community_metadata_job_guards(data)
    target = data
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = value
    with pytest.raises(AssertionError):
        assert_community_metadata_job_guards(data)


def test_active_ci_uses_checked_local_python_and_platform_guards() -> None:
    workflow_guards = {
        "advisory-types.yml": assert_advisory_job_guards,
        "scorecard.yml": assert_scorecard_job_guards,
        "privacy-secrets.yml": assert_shared_privacy_job_guards,
        "repository-health.yml": assert_repository_health_job_guards,
        "fair-software.yml": assert_fair_metadata_job_guards,
        "community-standards.yml": assert_community_metadata_job_guards,
        "opengrep-qodana.yml": assert_qodana_job_guards,
        "merge-conflict-reconcile.yml": assert_merge_conflict_observer_contract,
        "merge-conflict-ci.yml": assert_ci_observer_contract,
    }
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        data = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        assert_hosted_push_branches(data, path)
        if path.name == "offline-ai-security.yml":
            assert_offline_security_caller_contract(data)
            continue
        if path.name == "lineage-verifier.yml":
            job = data["jobs"]["runtime"]
            variants = {(entry["os"], entry["installer"]) for entry in job["strategy"]["matrix"]["include"]}
            assert variants == {
                ("macos-latest", "uv"),
                ("macos-latest", "setup-python"),
                ("ubuntu-latest", "uv"),
                ("windows-latest", "uv"),
            }
            assert job["timeout-minutes"] == "10"
            commands = [step.get("run", "") for step in job["steps"]]
            assert any("uv venv --python 3.15.2 .venv-lineage" in command for command in commands)
            assert any("-I -S scripts/hosted_lineage.py --probe" in command for command in commands)
            assert any(command.endswith("-I -S scripts/hosted_lineage.py") for command in commands)
            assert all("upload-artifact@" not in step.get("uses", "") for step in job["steps"])
            continue
        if path.name == "cross-platform.yml":
            job = data["jobs"]["tests"]
            assert job["strategy"]["matrix"]["os"] == ["ubuntu-latest", "windows-latest"]
            assert job["timeout-minutes"] == "40"
            commands = [step.get("run", "") for step in job["steps"]]
            assert any("assert sys.version_info[:3] == (3, 15, 2)" in command for command in commands)
            assert any(
                "scripts/run_bounded.py" in command and "nox -s tests" in command for command in commands
            )
            assert any("nox -s tests" in command for command in commands)
            assert all("upload-artifact@" not in step.get("uses", "") for step in job["steps"])
            continue
        if path.name in workflow_guards:
            workflow_guards[path.name](data)
            continue
        if path.name in {"package-portability.yml", "scientific-reproduction.yml"}:
            assert_portable_package_job(data, reproduce=path.name == "scientific-reproduction.yml")
            continue
        if path.name in {"release-candidate.yml", "dependency-lock.yml"}:
            assert set(data["on"]) == {"workflow_dispatch"}
            assert data["on"]["workflow_dispatch"]["inputs"]["expected_sha"]["required"] == "true"
            for job in data["jobs"].values():
                expected = "ubuntu-latest" if path.name == "release-candidate.yml" else "ubuntu-26.04"
                assert job["runs-on"] == expected
                commands = [s.get("run", "") for s in job["steps"]]
                assert any('test "$GITHUB_SHA" = "$EXPECTED_SHA"' in c for c in commands)
                assert any("scripts/run_bounded.py --max-rss-mib 4096" in c for c in commands)
                assert any("scripts/publication_boundary.py export" in c for c in commands)
            continue
        assert_reference_job_guards(data, path)
    deferred = ROOT / "conductor/roadmap/deferred-workflows"
    for name in ("release-candidate.yml", "dependency-lock.yml"):
        assert not (deferred / name).exists()
        assert (ROOT / ".github/workflows" / name).is_file()


def test_linux_audit_requires_source_bound_lock_and_actual_audits() -> None:
    data = yaml.load((ROOT / ".github/workflows/linux-audit.yml").read_text(), Loader=yaml.BaseLoader)
    job = data["jobs"]["audit-lock"]
    assert job["runs-on"] == "ubuntu-26.04"
    assert job["env"]["TOBAC_REQUIRE_LOCK"] == "1"
    assert job["timeout-minutes"] == "40"
    commands = [step.get("run", "") for step in job["steps"]]
    assert any("verify --profile audit" in command for command in commands)
    assert any("platform.machine() == 'x86_64'" in command for command in commands)
    assert any("-s strict_all security" in command for command in commands)


def test_actionlint_extension_is_one_exact_hosted_label() -> None:
    """Keep the dated runner-table correction narrower than a lint suppression."""
    data = yaml.load((ROOT / ".github/actionlint.yaml").read_text(), Loader=yaml.BaseLoader)
    assert data == {"self-hosted-runner": {"labels": ["ubuntu-26.04"]}}
    policy = json.loads((ROOT / "engineering/publication-policy.json").read_text())
    assert ".github/actionlint.yaml" in policy["public_paths"]


def assert_shared_privacy_job_guards(data) -> None:
    """Qualify one isolated scanner without changing scientific runtime guards.

    The reviewed shared action runs on Linux and provisions its own Python 3.12
    environment because Presidio currently excludes Python 3.15. Only this exact
    immutable action is excepted from the native scientific workload contract.
    """
    assert set(data) == {"name", "on", "permissions", "concurrency", "jobs"}
    assert data["permissions"] == {"contents": "read"}
    assert set(data["on"]) == {"push", "merge_group", "schedule", "workflow_dispatch"}
    assert data["on"]["workflow_dispatch"]["inputs"]["profile"]["options"] == ["repository", "sensitive"]
    assert set(data["jobs"]) == {"privacy-and-secrets"}
    job = data["jobs"]["privacy-and-secrets"]
    assert set(job) == {"name", "runs-on", "timeout-minutes", "steps"}
    assert job["name"] == "privacy-and-secrets"
    assert job["runs-on"] == "ubuntu-26.04"
    assert job["timeout-minutes"] == "30"
    assert len(job["steps"]) == 2
    checkout, scanner = job["steps"]
    assert all(set(step) == {"name", "uses", "with"} for step in job["steps"])
    assert checkout["uses"] == "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
    assert checkout["with"] == {"fetch-depth": "0", "persist-credentials": "false", "submodules": "false"}
    assert scanner["uses"] == (
        "edithatogo/repository-standards/.github/actions/privacy-secrets@"
        "aeb8abbb203f0de52371dce579054106179a47ac"
    )
    assert scanner["with"] == {"profile": "${{ inputs.profile || 'repository' }}"}


def assert_qodana_job_guards(data) -> None:
    """Keep the pinned advisory source scan separate from scientific qualification."""
    assert set(data) == {"name", "on", "permissions", "concurrency", "jobs"}
    assert data["permissions"] == {"contents": "read"}
    assert data["on"] == {"push": {"branches": ["main"]}, "workflow_dispatch": ""}
    assert data["concurrency"]["cancel-in-progress"] == "false"
    assert set(data["jobs"]) == {"qodana"}
    job = data["jobs"]["qodana"]
    assert set(job) == {"name", "runs-on", "timeout-minutes", "env", "steps"}
    assert job["runs-on"] == "ubuntu-24.04"
    assert job["timeout-minutes"] == "20"
    assert job["env"] == {
        "SEMGREP_SEND_METRICS": "off",
        "OPENGREP_SEND_METRICS": "off",
        "SEMGREP_ENABLE_VERSION_CHECK": "0",
        "OPENGREP_ENABLE_VERSION_CHECK": "0",
    }
    assert len(job["steps"]) == 6
    harden, checkout, python, environment, acquire, scan = job["steps"]
    assert set(harden) == {"name", "uses", "with"}
    assert harden["uses"] == "step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c"
    assert harden["with"] == {"egress-policy": "audit"}
    assert set(checkout) == {"uses", "with"}
    assert checkout["uses"] == "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
    assert checkout["with"] == {"persist-credentials": "false", "submodules": "false"}
    assert set(python) == {"uses", "with"}
    assert python["uses"] == "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"
    assert python["with"] == {"python-version": QUALIFIED_PYTHON}
    for step in (environment, acquire):
        assert set(step) == {"name", "shell", "run"}
        assert step["shell"] == "bash"
        assert step["run"].startswith("set -euo pipefail\n")
    runtime = environment["run"]
    assert "test -e .venv-ci || test -L .venv-ci" in runtime
    assert "python -m venv --without-pip .venv-ci" in runtime
    assert ".venv-ci/bin/python -I -" in runtime
    assert 'platform.python_implementation() != "CPython"' in runtime
    assert "sys.version_info[:3] != (3, 15, 2)" in runtime
    assert "sys.prefix == sys.base_prefix" in runtime
    assert 'Path(sys.prefix).resolve() != Path(".venv-ci").resolve()' in runtime
    assert '"$GITHUB_WORKSPACE/.venv-ci/bin" >> "$GITHUB_PATH"' in runtime
    download = acquire["run"]
    digest = "37e93f4da5fd04a18c5c1febbdd12f7e98dfccd4d0c9cf2593bcb25eeb462da0"
    assert "https://github.com/opengrep/opengrep/releases/download/v2.0.0/opengrep_linux_x86" in download
    assert "--proto '=https'" in download
    assert "--proto-redir '=https'" in download
    assert "--max-filesize 201326592" in download
    assert "-eq 161274624" in download
    assert digest in download
    assert download.index("sha256sum --check --status") < download.index("chmod 0500")
    assert download.index("chmod 0500") < download.index("--version")
    assert "= '2.0.0'" in download
    assert set(scan) == {"name", "uses", "with"}
    assert scan["uses"] == (
        "edithatogo/repository-standards/.github/actions/opengrep-qodana-profiles@"
        "63c3d0b76d975d00b5bf42a74ceca500311934dc"
    )
    assert scan["with"] == {
        "engine_path": "${{ runner.temp }}/opengrep-qodana/opengrep",
        "engine_version": "2.0.0",
        "engine_sha256": digest,
        "source_path": ".",
        "profiles": "auto",
    }


@pytest.mark.parametrize(
    ("keys", "value"),
    [
        (("permissions", "security-events"), "write"),
        (("on", "pull_request"), ""),
        (("jobs", "qodana", "continue-on-error"), "true"),
        (("jobs", "qodana", "steps", 0, "if"), "false"),
        (("jobs", "qodana", "steps", 3, "run"), "python --version\n"),
        (("jobs", "qodana", "steps", 4, "run"), "chmod +x /tmp/opengrep\n"),
        (("jobs", "qodana", "steps", 5, "uses"), "edithatogo/repository-standards@main"),
        (("jobs", "qodana", "steps", 5, "with", "source_path"), "src"),
        (("jobs", "qodana", "steps", 5, "with", "profiles"), "python"),
        (("jobs", "qodana", "steps", 5, "with", "engine_sha256"), "0" * 64),
    ],
)
def test_qodana_guard_rejects_permission_execution_or_scope_drift(keys, value) -> None:
    data = yaml.load((ROOT / ".github/workflows/opengrep-qodana.yml").read_text(), Loader=yaml.BaseLoader)
    target = data
    for key in keys[:-1]:
        target = target[key]
    target[keys[-1]] = value
    with pytest.raises(AssertionError):
        assert_qodana_job_guards(data)


def assert_reference_job_guards(data, path) -> None:
    for name, job in data["jobs"].items():
        assert "lock" not in job.get("strategy", {}).get("matrix", {}).get("session", [])
        runner = job["runs-on"]
        if runner == "${{ matrix.os }}":
            assert {entry["os"] for entry in job["strategy"]["matrix"]["include"]} == {"macos-latest"}
        else:
            linux = path.name == "linux-audit.yml" or (path.name == "engineering.yml" and name == "boundary")
            allowed = {"ubuntu-26.04"} if linux else {"macos-latest", "macos-15-intel"}
            assert runner in allowed, (path, runner)
        commands = [step.get("run", "") for step in job["steps"]]
        assert any(
            ".venv-ci/bin/python -c" in command and "assert sys.version_info[:3] == (3, 15, 2)" in command
            for command in commands
        ), path
        for command in commands:
            if "uvx " in command:
                assert ".venv-ci/bin/python scripts/run_bounded.py" in command, path


def assert_portable_package_job(data, *, reproduce=False) -> None:
    assert data["on"]["push"].get("paths-ignore") == ["conductor/status.md"]
    assert "workflow_dispatch" in data["on"]
    job = data["jobs"]["reproduce" if reproduce else "portable"]
    assert job["strategy"]["matrix"]["os"] == ["ubuntu-latest", "windows-latest"]
    assert job["timeout-minutes"] == "40"
    assert job["env"]["TOBAC_REQUIRE_LOCK"] == "1"
    commands = [step.get("run", "") for step in job["steps"]]
    assert any("assert sys.version_info[:3] == (3, 15, 2)" in c for c in commands)
    assert any("verify --profile runtime" in c for c in commands)
    assert any("scripts/hosted_lineage.py --configure" in c for c in commands)
    sessions = "-s reproduce" if reproduce else "-s package clean_package"
    executions = [s for s in job["steps"] if sessions in s.get("run", "")]
    assert {s["if"] for s in executions} == {"runner.os == 'Linux'", "runner.os == 'Windows'"}
    linux = next(s for s in executions if s["if"] == "runner.os == 'Linux'")
    assert "--max-rss-mib 4096 --timeout 2100" in linux["run"]
    assert any("scripts/publication_boundary.py export" in c for c in commands)


def test_all_eight_scientific_variants_are_compared_after_native_gated_nox() -> None:
    data = yaml.load(
        (ROOT / ".github/workflows/scientific-reproduction.yml").read_text(), Loader=yaml.BaseLoader
    )
    commands = [s.get("run", "") for s in data["jobs"]["reproduce"]["steps"]]
    assert any(
        "scripts/run_m2_publication.py --out outputs/engineering/reproduction-no-grid" in c for c in commands
    )
    assert any("scripts/check_scientific_reproduction.py" in c for c in commands)


def test_manual_release_keeps_complete_gates_and_inspected_failure_evidence() -> None:
    data = yaml.load((ROOT / ".github/workflows/release-candidate.yml").read_text(), Loader=yaml.BaseLoader)
    job = data["jobs"]["qualify"]
    assert job["if"] == "github.ref == 'refs/heads/main'"
    commands = [s.get("run", "") for s in job["steps"]]
    assert any("-s tests quality strict_all security reproduce package clean_package" in c for c in commands)
    assert any("scripts/hosted_lineage.py --configure" in c for c in commands)
    assert any("scripts/check_scientific_reproduction.py" in c for c in commands)
    assert any("git ls-remote origin refs/heads/main" in c for c in commands)
    uploads = [s for s in job["steps"] if "upload-artifact@" in s.get("uses", "")]
    assert all(s["with"]["path"].startswith("artifact-exports/") for s in uploads)
    assert uploads[0]["if"] == "always() && steps.evidence.outcome == 'success'"
    assert uploads[1]["if"] == "success()"


def test_manual_candidates_install_hashes_without_promoting_locks() -> None:
    text = (ROOT / ".github/workflows/dependency-lock.yml").read_text()
    assert "uv pip sync --python .venv-candidate/bin/python --require-hashes" in text
    assert "uv pip check --python .venv-candidate/bin/python" in text
    assert "scripts/lock_receipt.py verify" in text
    assert "outputs/engineering/lock-candidate/" in text
    assert "git push" not in text
    data = yaml.load(text, Loader=yaml.BaseLoader)
    uploads = [s for s in data["jobs"]["resolve"]["steps"] if "upload-artifact@" in s.get("uses", "")]
    assert all(s["with"]["path"].startswith("artifact-exports/") for s in uploads)


@pytest.mark.skipif(
    sys.platform == "win32", reason="Manual Linux release uses POSIX executable bash fixtures"
)
@pytest.mark.parametrize("status", [0, 2])
def test_release_preserves_actual_preflight_status_and_json_evidence(tmp_path, status) -> None:
    data = yaml.load((ROOT / ".github/workflows/release-candidate.yml").read_text(), Loader=yaml.BaseLoader)
    run = next(s["run"] for s in data["jobs"]["qualify"]["steps"] if "lineage_status=$?" in s.get("run", ""))
    capture = run[run.index("mkdir -p outputs/engineering") :]
    interpreter = tmp_path / ".venv-ci/bin/python"
    interpreter.parent.mkdir(parents=True)
    interpreter.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + ' "$@"\n')
    interpreter.chmod(0o755)
    script = tmp_path / "scripts/hosted_lineage.py"
    script.parent.mkdir()
    script.write_text(
        'import json\nprint(json.dumps({"runtime_probe": {}}))\n'
        f'print(json.dumps({{"success": {status == 0}}}))\nraise SystemExit({status})\n'
    )
    bash = shutil.which("bash") or "/bin/bash"
    result = subprocess.run(  # noqa: S603 -- Execute the owned workflow capture against isolated synthetic receipts.
        [bash, "-e", "-c", capture], cwd=tmp_path, capture_output=True, check=False, timeout=30
    )
    assert result.returncode == status
    evidence = json.loads((tmp_path / "outputs/engineering/lineage-preflight.json").read_text())
    assert evidence == [{"runtime_probe": {}}, {"success": status == 0}]


def assert_scorecard_job_guards(data) -> None:
    """Keep the non-Python assessment bounded and restricted to pinned actions."""
    assert "branch_protection_rule" in data["on"]
    assert "schedule" in data["on"]
    assert "pull_request_target" not in data["on"]
    job = data["jobs"]["analysis"]
    assert job["runs-on"] == "ubuntu-latest"
    assert job["timeout-minutes"] == "20"
    assert job["permissions"] == {
        "contents": "read",
        "security-events": "write",
        "id-token": "write",
        "actions": "read",
    }
    assert all("run" not in step for step in job["steps"])
    assert job["steps"][0]["with"]["persist-credentials"] == "false"
    analysis = job["steps"][1]
    assert analysis["uses"] == "ossf/scorecard-action@23f22cd43608bae7a1f1fa2603d7314dee9538a5"
    assert analysis["with"]["results_format"] == "sarif"
    assert analysis["with"]["results_file"] == "results.sarif"
    publish = " ".join(analysis["with"]["publish_results"].split())
    assert publish == (
        "${{ github.event.repository.visibility == 'public' "
        "&& github.ref == format('refs/heads/{0}', github.event.repository.default_branch) "
        "&& (github.event_name == 'push' || github.event_name == 'schedule' "
        "|| github.event_name == 'branch_protection_rule' "
        "|| github.event_name == 'workflow_dispatch') }}"
    )
    artifacts = [step for step in job["steps"] if "upload-artifact@" in step.get("uses", "")]
    assert len(artifacts) == 1
    assert artifacts[0]["uses"] == "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
    assert artifacts[0]["with"]["path"] == "results.sarif"
    assert artifacts[0]["with"]["if-no-files-found"] == "error"
    assert artifacts[0]["with"]["retention-days"] == "30"


@pytest.mark.parametrize(
    ("workflow", "job_name"), [("ci.yml", "numerical"), ("longitudinal.yml", "longitudinal")]
)
def test_scientific_workloads_verify_hash_lock_before_installation(workflow, job_name) -> None:
    """Reject version-only installs and an isolated, floating build backend."""
    data = yaml.load((ROOT / ".github/workflows" / workflow).read_text(), Loader=yaml.BaseLoader)
    commands = [
        line.strip() for step in data["jobs"][job_name]["steps"] for line in step.get("run", "").splitlines()
    ]
    verification = next(i for i, line in enumerate(commands) if "scripts/lock_receipt.py verify" in line)
    assert "--profile runtime --path engineering/requirements.lock" in commands[verification]
    installs = [(i, shlex.split(line)) for i, line in enumerate(commands) if "-m pip install" in line]
    assert len(installs) == 2
    dependencies, project = installs
    build = next(i for i, line in enumerate(commands) if "scripts/build_checkout_wheel.py" in line)
    assert verification < dependencies[0] < build < project[0]
    assert dependencies[1][-4:] == ["install", "--require-hashes", "-r", "engineering/requirements.lock"]
    assert shlex.split(commands[build])[-2:] == [
        "scripts/build_checkout_wheel.py",
        "$RUNNER_TEMP/tobac-checkout",
    ]
    assert project[1][-6:] == [
        "install",
        "--no-deps",
        "--no-index",
        "--require-hashes",
        "-r",
        "$RUNNER_TEMP/tobac-checkout/requirements.txt",
    ]
    for _, command in installs:
        assert command[0] == ".venv-ci/bin/python"
        assert "scripts/run_bounded.py" in command
