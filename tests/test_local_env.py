import json
import shlex
import shutil
import subprocess
from dataclasses import replace
from itertools import repeat
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest

from noema_ci.adapters import get_adapter
from noema_ci.diagnosis.dossier import build_dossier, extract_log_errors
from noema_ci.environment import local_env as local
from noema_ci.experiment.replay_config import validate_config
from noema_ci.repair.task_runner import credential_cleaner
from noema_ci.repro import Env, docker
from noema_ci.repro.docker import DEFAULT_IMAGE, cache_volume
from tests.test_repro_docker import docker_cli, make_probe_wheel, real_docker
from tests.test_task_runner import configuration
from tests.test_workspace import git, task

KEY = "private-local-fixture-key"
INNER = dict(kind="local", setup_timeout_seconds=45, command_timeout_seconds=15)
NODE = "test_app.py::test_value"
LINT = "app.py:3:1: F401 'os' imported but unused"
ARCHIVED = "core.py:4:1: F821 undefined name 'x'\n" + LINT
OFFLINE_PIP = "ERROR: Could not find a version that satisfies the requirement ci-probe"
WEBUI_F821 = "webui.py:28:12: F821 Undefined name `cmd_opts`"
RUFF_LOG = "##[group]Run ruff check .\n##[endgroup]\n" + WEBUI_F821


def local_config():
    return configuration() | dict(inner=INNER.copy(), backend=dict(kind="docker", network="setup"))


@pytest.mark.parametrize(
    "inner,backend",
    [
        (INNER, {"kind": "none"}),
        (dict(kind="local", setup_timeout_seconds=20), dict(kind="docker", network="setup")),
        (INNER | {"command_timeout_seconds": 0}, dict(kind="docker", network="setup")),
    ],
)
def test_invalid_local_config(inner, backend):
    with pytest.raises(ValueError):
        validate_config(configuration() | dict(inner=inner, backend=backend))


class Backend:
    def __init__(self, work, **options):
        self.work = work
        self.options = options
        self.connected = True
        self.calls = []
        self.pull_timeout = 30
        self.install = self.current_test = 0
        self.base_test = "PASSED " + NODE
        self.repro = [1, 1]
        self.diagnostics = repeat(LINT)

    def prepare(self, task):
        return Env(task.id, "fixture-container", self.work, self.options["image"])

    def prepare_python_prefix(self, env):
        assert self.connected and not self.calls
        return "Prepared Python prefix directories: /usr/local."

    def offline(self, env):
        self.connected = False

    def cleanup(self, env):
        pass

    def run(self, env, cmd, timeout, *, network=False):
        assert self.connected is network
        self.calls.append((cmd, timeout, network))
        if cmd.startswith("for f in "):
            return 0, "\0\0"
        if "HTTPConnection" in cmd:
            return 0, ""
        if network:
            if isinstance(self.install, Exception):
                raise self.install
            return self.install, KEY
        if "reproduce-probe" in cmd:
            return self.repro.pop(0), next(self.diagnostics) + "\n" + "x" * 4100 + " " + KEY
        if "-rfEp" in cmd:
            assert (self.work / "app.py").read_text() == "bad" and not (self.work / "agent.bin").exists()
            (self.work / "baseline-output").touch()
            return int(self.base_test.startswith("FAILED")), self.base_test + "\nbaseline summary"
        assert (self.work / "app.py").read_text() == "fixed"
        (self.work / "agent.bin").write_bytes(b"test side effect")
        return self.current_test, "FAILED " + NODE + " - AssertionError: " + KEY + "\n1 failed"


@pytest.fixture
def trial(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "--template=")
    (work / "app.py").write_text("bad")
    (work / "test_app.py").write_text("import app")
    git(work, "add", ".")
    git(work, "commit", "-m", "fixture")
    base = git(work, "rev-parse", "HEAD")
    record = task(base, "d" * 40)
    (tmp_path / "workflows").mkdir()
    (tmp_path / "workflows/fixture.yml").touch()
    cfg = local_config()
    monkeypatch.setenv("FIXTURE_KEY", KEY)
    env = local.LocalEnvironment(cfg, credential_cleaner(cfg))
    backend = Backend(work, image=DEFAULT_IMAGE)
    monkeypatch.setattr(local, "DockerBackend", Mock(return_value=backend))
    adapter = Mock(wraps=get_adapter("python"))
    spec = dict(
        image=DEFAULT_IMAGE,
        setup=[dict(name="check", run="pip check", env={"CHECK": "a b"}, working_directory="pkg dir")],
        env={},
        blockers=[],
        notes=[],
        repro_command="reproduce-probe",
        repro_env={},
        repro_working_directory=None,
        pypi_wayback=None,
    )
    adapter.env_spec.return_value = spec
    monkeypatch.setattr(local, "locate_failure", lambda *_: {})

    def prepare(log=ARCHIVED):
        dossier = build_dossier(record, [("build", log)])
        env.prepare(record, work, tmp_path, adapter, dossier=dossier)

    yield env, backend, spec, work, base, prepare
    env.close()


@pytest.mark.parametrize("status", ["blocked", "setup_failed", "not_reproduced", "reproduced"])
def test_prepare_states_and_prompt(trial, status):
    env, backend, spec, work, base, prepare = trial
    if status == "blocked":
        spec["blockers"] = ["unsupported service"]
    if status == "setup_failed":
        backend.install = 124
    if status == "not_reproduced":
        backend.repro = [1, 0]
    prepare()
    assert not backend.connected and env.record["status"] == status
    assert KEY not in json.dumps(env.record) and KEY not in env.prompt()
    assert "without network" in env.prompt() and "real CI" in env.prompt()
    if status != "reproduced":
        assert env.gate(work, base, None)["status"] == "skipped"
    if status == "blocked":
        assert not backend.calls and not env.record["notes"]
    else:
        assert "Prepared Python prefix directories: /usr/local." in env.record["notes"]
        cmd, timeout, connected = backend.calls[0]
        assert "cd -- 'pkg dir'" in cmd and "'CHECK=a b'" in cmd and connected and timeout == 45
        assert len(env.record["reproduction"]) == (0 if status == "setup_failed" else 2)
        assert backend.calls[1][0].startswith("for f in ") and backend.calls[1][1:] == (45, True)
        assert all(not online and seconds == 15 for _, seconds, online in backend.calls[2:])


@pytest.mark.parametrize(
    "prefix,failure,expected",
    [
        ("/usr/local", None, "Prepared"),
        ("/opt/python with spaces", None, "Prepared"),
        ("/usr", None, "protected directory"),
        ("/", None, "protected directory"),
        ("", None, "interpreter unavailable"),
        ("/workspace/package", None, "protected directory"),
        ("/usr/lib", None, "protected directory"),
        ("/usr/local", docker.DockerError, "fresh container"),
        ("/usr/local", docker._ControlTimeout, "fresh container"),
    ],
)
def test_python_prefix_before_setup(trial, monkeypatch, prefix, failure, expected):
    env, backend, _, _, _, prepare = trial
    backend.prepare = Mock(side_effect=lambda task: Env(task.id, uuid4().hex, backend.work, DEFAULT_IMAGE))
    backend.cleanup, backend.run = Mock(), Mock(wraps=backend.run)
    backend.prepare_python_prefix = docker.DockerBackend.prepare_python_prefix.__get__(backend)
    monkeypatch.setattr(docker, "_host_user", lambda: "1234:4321")

    def control(*args):
        assert not backend.calls
        if "--user" not in args:
            assert args[1:3] == ("--workdir", "/") and "sys.prefix" in args[-1]
            return json.dumps(prefix) if prefix else ""
        if failure:
            raise failure("fixture diagnostic")
        return ""

    calls = Mock(side_effect=control)
    monkeypatch.setattr(docker, "docker_control", calls)
    prepare()
    assert env.record["status"] == "reproduced" and len(env.record["setup"]) == 1
    assert any(expected in note for note in env.record["notes"])
    assert backend.prepare.call_count == (2 if failure else 1)
    assert all(call.args[0] == env.env for call in backend.run.call_args_list)
    if failure:
        backend.cleanup.assert_called_once()
        assert backend.cleanup.call_args.args[0] != env.env
        assert backend.prepare.call_args_list[0] == backend.prepare.call_args_list[1]
    else:
        backend.cleanup.assert_not_called()
    if expected in ("Prepared", "fresh container"):
        assert calls.call_count == 2
        args = calls.call_args.args
        assert args[1:5] == ("--user", "0:0", "--workdir", "/") and args[-3:] == ("prefix", prefix, "1234")
        assert "-P " in args[-4] and "-xdev -type d" in args[-4] and "fixture" not in " ".join(args)
    else:
        calls.assert_called_once()


@pytest.mark.parametrize(
    "log,diagnostics,codes,matches,status",
    [
        (RUFF_LOG, [WEBUI_F821] * 2, [1, 1], [True, True], "reproduced"),
        (RUFF_LOG, [WEBUI_F821.replace("F821", "F822")] * 2, [1, 1], [False, False], "not_reproduced"),
        (
            RUFF_LOG,
            [WEBUI_F821.replace("Undefined name", "Different message")] * 2,
            [1, 1],
            [False, False],
            "not_reproduced",
        ),
        (ARCHIVED, [LINT, LINT], [1, 1], [True, True], "reproduced"),
        (ARCHIVED, [OFFLINE_PIP, OFFLINE_PIP], [1, 1], [False, False], "not_reproduced"),
        (ARCHIVED, [LINT, OFFLINE_PIP], [1, 1], [True, False], "not_reproduced"),
        ("", [LINT, LINT], [1, 1], [False, False], "not_reproduced"),
        (ARCHIVED, [LINT, LINT], [1, 124], [True, True], "not_reproduced"),
    ],
)
def test_reproduction_matches_dossier_on_both_runs(trial, log, diagnostics, codes, matches, status):
    env, backend, _, work, base, prepare = trial
    backend.diagnostics, backend.repro = iter(diagnostics), codes.copy()
    prepare(log)
    runs = env.record["reproduction"]
    assert [r["exit_code"] for r in runs] == codes
    assert [r["signature_matched"] for r in runs] == matches
    assert all(diagnostic not in run["output"] for diagnostic, run in zip(diagnostics, runs))
    assert env.record["status"] == status
    if not all(matches):
        assert ("did not match" if log else "no error signature") in env.record["notes"][-1]
    if status == "not_reproduced":
        assert env.gate(work, base, None)["status"] == "skipped"


@pytest.mark.parametrize(
    "ci,observed,matches",
    [
        ("error: unexpected token", "error: unexpected token", True),
        ("error: unexpected token", "error: missing token", False),
        ("error: unexpected token", "error: unexpected token\n" + LINT, False),
        ("error: control line\nerror: unexpected token", "error: unexpected token", False),
        ("error: unexpected token", "ordinary output", False),
        ("error: command failed with exit status 1", "error: command failed with exit status 2", False),
        ("error: process exited with code 1", "error: process exited with code 1", False),
        ("error:", "error:", False),
        ("ordinary output", "ordinary output", False),
    ],
)
def test_generic_reproduction_requires_a_matching_diagnostic(trial, ci, observed, matches):
    env, backend, _, _, _, prepare = trial
    assert get_adapter("python").extract_errors(ci) == []
    backend.diagnostics = repeat(observed)
    prepare(f"##[group]Run check\n##[endgroup]\n{ci}\n##[error]Process completed with exit code 1.")
    assert [r["signature_matched"] for r in env.record["reproduction"]] == [matches, matches]
    assert env.record["status"] == ("reproduced" if matches else "not_reproduced")


@pytest.mark.parametrize("diagnostic", [LINT, "FAILED test_app.py::test_value - AssertionError: invalid value"])
def test_shared_extraction_preserves_adapter_evidence(diagnostic):
    adapter = get_adapter("python")
    log = "error: generic preamble\n" + diagnostic
    original = adapter.extract_errors(log)
    assert original and json.dumps(extract_log_errors(log, adapter)) == json.dumps(original)


@pytest.mark.parametrize("install", [0, 1, RuntimeError("setup " + KEY)])
def test_proxy_lifecycle_and_rewrite(trial, monkeypatch, install):
    env, backend, spec, _, _, prepare = trial
    spec["pypi_wayback"] = url = "http://localhost:8629"
    spec["env"] = {"PIP_INDEX_URL": url + "/2024-01-01"}
    spec["setup"][0]["run"] += " " + url + "/old"
    backend.install = install
    ensure, remove = Mock(), Mock()
    monkeypatch.setattr(local, "ensure_image", ensure)
    monkeypatch.setattr(local, "remove_container", remove)
    control = Mock(
        side_effect=["task-instance", "proxy", '[{"Mounts":[],"Config":{"Env":[]}}]', "[]", "", "172.17.0.5"]
    )
    monkeypatch.setattr(local, "docker_control", control)
    prepare()
    ensure.assert_called_once_with(local.WAYBACK, 30)
    assert local.WAYBACK.endswith("@sha256:9f8e60cb4dcc03e5e27b37bacc809492e755ad39b95641aa9d90db3127cd36fd")
    args = control.call_args_list[1].args
    name = args[args.index("--name") + 1]
    assert args == (
        "create",
        "--pull=never",
        "--name",
        name,
        "--network",
        "bridge",
        "--label",
        "noema-ci=1",
        "--label",
        "noema-ci-instance=task-instance",
        "--memory",
        "512m",
        "--cpus",
        "1",
        "--pids-limit",
        "256",
        "--security-opt",
        "no-new-privileges",
        "--",
        local.WAYBACK,
    )
    assert backend.calls[1][0].count("http://172.17.0.5:8080/") == 2
    for variable in ("PIP_TRUSTED_HOST", "UV_INSECURE_HOST"):
        assert f"{variable}=172.17.0.5 " in backend.calls[1][0]
        assert all(variable not in cmd for cmd, _, online in backend.calls if not online)
    remove.assert_called_once_with(name, discard_anonymous=True)
    assert not backend.connected and env.record["used_proxy"] and KEY not in json.dumps(env.record)
    assert env.record["status"] == ("reproduced" if install == 0 else "setup_failed")


@pytest.mark.parametrize(
    "original,expected", [("PASSED " + NODE, "fail"), ("FAILED " + NODE, "pass"), ("SKIPPED example", "pass")]
)
def test_baseline_requires_positive_pass_and_restores_candidate(trial, original, expected):
    env, backend, _, work, base, prepare = trial
    prepare()
    (work / "app.py").write_text("fixed")
    (work / "agent.bin").write_bytes(b"\x00candidate\xff")
    files = ["test_app.py", "test_new.py"]
    (work / "test_new.py").touch()
    env.adapter.related_tests.side_effect = [files, list(reversed(files))]
    backend.current_test, backend.base_test, backend.repro = 1, original, [0, 0]
    for _ in range(2):
        result = env.gate(work, base, None)
        assert result["status"] == expected and KEY not in json.dumps(result)
        assert (work / "app.py").read_text() == "fixed"
        assert (work / "agent.bin").read_bytes() == b"\x00candidate\xff"
        assert not (work / "baseline-output").exists()
    assert sum("-rfEp" in cmd for cmd, _, _ in backend.calls) == 1


def test_restore_failure_stops_gate_and_preserves_original(trial, monkeypatch):
    env, backend, _, work, base, prepare = trial
    prepare()
    (work / "app.py").write_text("fixed")
    backend.repro = [1]
    rename = Path.rename

    def fail_restore(path, destination):
        if path.parent.name.startswith("candidate-") and destination == work / "app.py":
            raise OSError("restore " + KEY)
        return rename(path, destination)

    monkeypatch.setattr(Path, "rename", fail_restore)
    verdict = env.gate(work, base, None)
    assert verdict["status"] == "error" and "restore" in verdict["reason"] and KEY not in verdict["reason"]
    (held,) = work.parent.glob("candidate-*/app.py")
    assert held.read_text() == "fixed"


MISSING_PYTEST = (1, "/usr/local/bin/python: No module named pytest")


@pytest.mark.parametrize(
    "candidate,original,expected",
    [
        (MISSING_PYTEST, MISSING_PYTEST, "pass"),
        ((2, "ImportError: broken import\nERROR test_app.py - collection interrupted"), (0, "1 passed"), "fail"),
        ((124, "timeout"), (1, "FAILED " + NODE + " - AssertionError: old\n1 failed"), "fail"),
    ],
)
def test_incomplete_related_tests_compare_baseline(trial, candidate, original, expected):
    env, backend, _, work, base, prepare = trial
    prepare()
    (work / "app.py").write_text("fixed")
    observation = candidate[0], "x" * 4500 + "\n" + KEY + "\n" + candidate[1]
    backend.run = Mock(side_effect=[(0, ""), observation, original, (0, ""), (0, ""), observation, (0, "")])
    for _ in range(2):
        verdict = env.gate(work, base, None)
        assert verdict["status"] == expected and KEY not in json.dumps(verdict)
        assert len(verdict["reason"]) <= 4000 and f"candidate exit {candidate[0]}" in verdict["reason"]
        rows = verdict["test_results"]["results"]
        assert verdict["test_results"]["reproduction"] == dict(
            command="reproduce-probe",
            exit_code=0,
            baseline_exit_codes=[1, 1],
            target_disappeared=True,
            preexisting_count=0,
            workspace_changed=False,
        )
        assert verdict["test_results"]["files"] == ["test_app.py"]
        assert [r["exit_code"] for r in rows] == [candidate[0], original[0]]
        assert ("excluded" if expected == "pass" else "could not complete") in verdict["reason"]
        assert candidate[1].removeprefix("/usr/local/bin/python: ") in verdict["reason"]
        assert "/usr/local/bin/python" not in verdict["reason"]
    assert sum("-rfEp" in call.args[1] for call in backend.run.call_args_list) == 1


def test_unavailable_container_is_an_infrastructure_error(trial):
    env, backend, _, work, base, prepare = trial
    prepare()
    (work / "app.py").write_text("fixed")
    offline = (1, "Container stopped")
    backend.run = Mock(side_effect=[(0, ""), offline, offline, offline])
    verdict = env.gate(work, base, None)
    assert verdict["status"] == "error" and "Container stopped" in verdict["reason"]


@pytest.mark.parametrize(
    "output,code,reason",
    [
        ("app.py:8:1: F841 local variable assigned but never used", 1, None),
        (LINT, 1, "Target diagnostics still present"),
        ("app.py:9:1: E501 line too long", 1, "New diagnostics"),
        ("process exited", 1, "Cannot compare"),
        ("app.py:8:1: F841 local variable assigned but never used", 124, "Cannot compare"),
    ],
)
def test_candidate_compares_full_baseline_and_reports_formatter_changes(trial, output, code, reason):
    env, backend, _, work, base, prepare = trial
    old_error = "app.py:8:1: F841 local variable assigned but never used"
    backend.diagnostics = iter([LINT, LINT + "\n" + old_error])
    prepare(LINT)
    env.adapter.related_tests.return_value = ["test_app.py"]
    path = work / "app.py"
    path.write_text("candidate")

    def execute(container, cmd, timeout, *, network=False):
        if "reproduce-probe" in cmd:
            path.write_text("formatter rewrote this")
            return code, output
        return 0, "1 passed"

    backend.run = Mock(side_effect=execute)
    verdict = env.gate(work, base, None)
    assert path.read_text() == "candidate"
    if reason:
        assert verdict["status"] == "fail" and reason in verdict["reason"] and backend.run.call_count == 1
    else:
        assert verdict["status"] == "pass" and backend.run.call_count == 2
        assert verdict["test_results"]["reproduction"] == dict(
            command="reproduce-probe",
            exit_code=1,
            baseline_exit_codes=[1, 1],
            target_disappeared=True,
            preexisting_count=1,
            workspace_changed=True,
        )


def test_incomplete_new_test_has_no_baseline_run(trial):
    env, backend, _, work, base, prepare = trial
    prepare()
    (work / "test_new.py").write_text("import missing")
    backend.run = Mock(side_effect=[(0, ""), MISSING_PYTEST, (0, "")])
    verdict = env.gate(work, base, None)
    assert verdict["status"] == "pass" and verdict["test_results"]["results"][1]["exit_code"] is None


@pytest.mark.parametrize("exit_code,expected", [(0, "pass"), (1, "fail")])
def test_gate_without_comparable_target_uses_exit_code(trial, exit_code, expected):
    env, backend, _, work, base, prepare = trial
    prepare()
    env.target_signatures.clear()
    backend.run = Mock(return_value=(exit_code, LINT))
    result = env.gate(work, base, None)
    assert result["status"] == expected
    if exit_code:
        assert "Cannot compare" in result["reason"]
    else:
        assert result["test_results"]["reproduction"]["target_disappeared"] is None


def test_dependency_change_and_failed_reproduction(trial):
    env, backend, _, work, base, prepare = trial
    prepare()
    path = work / "requirements-dev.txt"
    path.touch()
    calls = len(backend.calls)
    assert env.gate(work, base, None)["status"] == "skipped" and len(backend.calls) == calls
    path.unlink()
    backend.repro = [124]
    gate = env.gate(work, base, None)
    assert gate["status"] == "fail" and "124" in gate["reason"] and "xxx" in gate["reason"]
    assert KEY not in gate["reason"] and len(gate["reason"]) <= 4000


@real_docker
def test_live_local_setup_reproduction_and_gate(tmp_path):
    pytest.importorskip("yaml")
    work = tmp_path / "checkout"
    work.mkdir()
    make_probe_wheel(work)
    script = work / "check.py"
    script.write_text("import ci_probe\nassert ci_probe.value == 1\n")
    (work / "test_check.py").write_text("import check\n")
    git(work, "init", "--template=")
    git(work, "add", ".")
    git(work, "commit", "-m", "fixture")
    base = git(work, "rev-parse", "HEAD")
    record = replace(task(base, "a" * 40), job_name="build", step_name="Test", repo="noema-ci-fixture/" + uuid4().hex)
    archive = tmp_path / "workflows"
    archive.mkdir()
    (archive / "fixture.yml").write_text("""jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: python -m pip install --no-index --no-deps --user ./*.whl
      - name: Test
        run: python check.py
""")
    cfg = local_config()
    env = local.LocalEnvironment(cfg, credential_cleaner(cfg))
    volume = cache_volume(record.repo)
    try:
        ci_log = (
            'Traceback (most recent call last):\n  File "/ci/check.py", line 2, in <module>\n'
            "    assert ci_probe.value == 1\nAssertionError"
        )
        env.prepare(record, work, tmp_path, get_adapter("python"), dossier=build_dossier(record, [("build", ci_log)]))
        assert env.record["image"] == DEFAULT_IMAGE and env.record["status"] == "reproduced", env.record
        assert [r["exit_code"] for r in env.record["reproduction"]] == [1, 1]
        assert all(r["signature_matched"] for r in env.record["reproduction"])
        assert all("AssertionError" in r["output"] for r in env.record["reproduction"])
        assert env.backend.run(env.env, "ls /sys/class/net", 5, network=False) == (0, "lo\n")
        script.write_text("import ci_probe\nassert ci_probe.value == 42\n")
        verdict = env.gate(work, base, None)
        assert verdict["status"] == "pass" and verdict["test_results"]["status"] == "skipped"
        assert [r["output"] for r in verdict["test_results"]["results"]] == ["No module named pytest"] * 2
    finally:
        env.close()
        if docker_cli("volume", "inspect", volume).returncode == 0:
            docker_cli("volume", "rm", volume).check_returncode()


@pytest.mark.parametrize(
    "pins",
    [
        [],
        {"owner/repo": "a" * 40},
        {"owner/repo@": "a" * 40},
        {"owner/repo@a": "x" * 40},
        {"owner/repo@main": "f" * 39},
        {"owner/repo@v1": None},
        {"a/b@x": "a" * 40, "A/B@x": "b" * 40},
    ],
)
def test_invalid_action_pins(pins):
    with pytest.raises(ValueError, match="action_pins"):
        validate_config(configuration() | dict(action_pins=pins))


def test_configured_action_pins_reach_adapter(trial):
    env, _, _, _, _, prepare = trial
    pins = {"a/b@release/v1": "A" * 40, "A/B@Release/v1": "b" * 40}
    cfg = validate_config(local_config() | dict(action_pins=pins))
    env.action_pins = local.LocalEnvironment(cfg, str).action_pins
    prepare()
    assert env.adapter.env_spec.call_args.kwargs["action_pins"] == pins


def test_observation_follows_the_first_located_failure():
    workflow = """jobs:
  earlier: {runs-on: windows-latest, steps: [{name: Test, run: pytest}]}
  build:
    runs-on: ubuntu-latest
    steps: [{name: Install, if: needs.flag, run: install}, {name: Test, run: pytest}]
"""
    record = replace(
        task("a" * 40, "b" * 40),
        job_name="earlier",
        step_name="Test",
        failed_jobs=[dict(job_name=n, steps=["Test"]) for n in ("earlier", "build")],
    )
    data = dict(
        task_id=record.id,
        run_id=123,
        repository="example/fixture",
        jobs=[
            dict(
                id=1,
                name="build",
                conclusion="failure",
                steps=[
                    dict(name=n, status="completed", conclusion=c, number=i)
                    for i, (n, c) in enumerate([("Install", "success"), ("Test", "failure")], 1)
                ],
            )
        ],
    )
    adapter = get_adapter("python")
    assert not local.plan_environment(record, workflow, adapter, None, baseline_steps=data)["blockers"]
    assert local.plan_environment(
        record, workflow, adapter, None, baseline_steps=dict(data, task_id="other")
    ) == local.plan_environment(record, workflow, adapter, None)


def test_prepare_reads_the_matching_baseline_steps_file(trial, tmp_path):
    env, _, _, _, _, prepare = trial
    directory = tmp_path / "baseline_steps"
    directory.mkdir()
    data = dict(
        task_id="fixture",
        run_id=19,
        repository="noema-ci-eval/fixture",
        jobs=[dict(id=42, name="build", conclusion="failure", steps=[])],
    )
    (directory / "fixture.json").write_text(json.dumps(data), encoding="utf-8")
    prepare()
    assert env.adapter.env_spec.call_args.kwargs["baseline_steps"] == data


@pytest.mark.parametrize("exit_code", [0, 1, 127])
def test_optional_hook_setup_records_outcome_then_reproduces_offline(trial, exit_code):
    env, backend, spec, _, _, prepare = trial
    spec["setup"].append(
        dict(spec["setup"][0], run="pre-commit install-hooks", name="Pre-install hooks", best_effort=True)
    )
    original = backend.run

    def run(container, cmd, timeout, *, network=False):
        if "install-hooks" in cmd:
            assert network and backend.connected
            return exit_code, "hook preparation output"
        return original(container, cmd, timeout, network=network)

    backend.run = run
    prepare()
    assert env.record["setup"][-1]["exit_code"] == exit_code
    assert env.record["setup"][-1]["output"] == "hook preparation output"
    assert env.record["status"] == "reproduced" and len(env.record["reproduction"]) == 2


@pytest.mark.parametrize("base_path", [None, "/usr/bin"])
def test_step_files_through_setup_reproduction_and_gate(trial, tmp_path, base_path):
    env, backend, spec, work, base, prepare = trial
    shell = shutil.which("sh")
    if not shell:
        pytest.skip("A POSIX shell is needed for the shell-backed fake")
    scratch = tmp_path / "runner-temp"
    scratch.mkdir()

    def run_shell(cmd, timeout):
        cmd = cmd.replace("/tmp/noema-", shlex.quote(scratch.as_posix()) + "/noema-")
        # Run only the synthetic workflow in a child shell, with an isolated runner temp directory.
        completed = subprocess.run(
            [shell, "-c", "unset RUNNER_OS GITHUB_ACTIONS NODE_OPTIONS\nexport PATH=/bin:/usr/bin\n" + cmd],
            cwd=work,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
        )
        return completed.returncode, completed.stdout.decode()

    def run(container, cmd, timeout, *, network=False):
        assert network is backend.connected
        if not cmd.startswith("for f in "):
            assert all(f"{name}=/tmp/" in cmd for name in files)
        return run_shell(cmd, timeout)

    backend.run = run
    files = ("GITHUB_ENV", "GITHUB_PATH", "GITHUB_OUTPUT", "GITHUB_STATE", "GITHUB_STEP_SUMMARY")
    fresh = "set -e\n" + "\n".join(f'test -f "${k}" && test ! -s "${k}" || exit 9' for k in files)
    consume = (
        fresh
        + """
test ! -e "$PREVIOUS_FILE"
test "$MULTI" = 'first

last=$HOME'
test -z "${RUNNER_OS+x}${GITHUB_ACTIONS+x}${NODE_OPTIONS+x}"
test "$GITHUB_PATH" != 'blocked'
"""
    )
    setup = (
        fresh
        + """
printf '%s\\n' "PREVIOUS_FILE=$GITHUB_ENV" 'VALUE=from-file' 'MULTI<<END' 'first' '' 'last=$HOME' 'END' \\
    'GITHUB_PATH=blocked' 'GITHUB_ACTIONS=yes' 'RUNNER_OS=other' 'NODE_OPTIONS=forbidden' >> "$GITHUB_ENV"
printf '%s\\n' /first '/space dir' /first >> "$GITHUB_PATH"
for f in "$GITHUB_OUTPUT" "$GITHUB_STEP_SUMMARY" "$GITHUB_STATE"; do echo arbitrary >> "$f"; done
"""
    )
    if base_path:
        setup += f'echo PATH={base_path} >> "$GITHUB_ENV"\n'
    base_path = base_path or "/bin:/usr/bin"
    spec["env"] = {"VALUE": "from-job"}
    spec["setup"] = [
        dict(name="optional", run=setup + "exit 7", env={}, working_directory=None, best_effort=True),
        dict(
            name="next",
            run=consume + 'test "$VALUE:$PATH" = "from-step:/first:/space dir:/bin"\necho /last >> "$GITHUB_PATH"',
            env={"VALUE": "from-step", "PATH": "/bin"},
            working_directory=None,
        ),
    ]
    offline = consume + f'test "$PATH" = {shlex.quote("/last:/first:/space dir:" + base_path)}\n'
    spec["repro_env"] = {"VALUE": "from-repro"}
    spec["repro_command"] = (
        offline + f'test "$VALUE" = from-repro\ntest "$(cat app.py)" = fixed || {{ echo "{LINT}"; exit 1; }}'
    )
    prepare()
    assert [s["exit_code"] for s in env.record["setup"]] == [7, 0], env.record
    assert env.record["status"] == "reproduced", env.record
    (work / "app.py").write_text("fixed")
    env.adapter.run_tests.return_value = offline + 'test "$VALUE" = from-file'
    verdict = env.gate(work, base, None)
    assert verdict["status"] == "pass" and verdict["test_results"]["passed"], verdict
    for exit_code in (0, 23):
        script = f"false\nprintf 'stdout\\n'\nprintf 'stderr\\n' >&2\nexit {exit_code}"
        original = run_shell(script, 15)
        assert original == (exit_code, "stdout\nstderr\n")
        assert run(env.env, env.command(script, errexit=False), 15) == original
    notes = " ".join(env.record["notes"])
    assert "MULTI" in notes and "GITHUB_PATH entries: 2" in notes and "from-file" not in notes


@pytest.mark.parametrize("content", ["malformed", "=hidden", "X<<", "X<<END\nsecret"])
def test_invalid_environment_file_fails_setup(trial, content):
    env, backend, _, _, _, prepare = trial
    backend.run = Mock(side_effect=[(0, "setup output"), (0, "EARLY=hidden\n" + content + "\0/bin\0")])
    prepare()
    (step,) = env.record["setup"]
    assert env.record["status"] == "setup_failed" and step["exit_code"] == 1
    assert "GITHUB_ENV" in step["output"] and content not in step["output"]
    assert env.exports == {"EARLY": "hidden"} and env.prepend_path == ["/bin"]
    assert "hidden" not in json.dumps(env.record)


def test_partial_preparation_keeps_container_offline_and_skips_reproduction(trial):
    env, backend, spec, work, base, prepare = trial
    spec.update(blockers=["unresolved expression: fixture"], setup_before_blocker=1)
    spec["setup"].append(dict(name="unknown", run="unknown-command", env={}, working_directory=None))
    prepare()
    assert not backend.connected
    assert [s["name"] for s in env.record["setup"]] == ["check"]
    assert env.record["status"] == "blocked" and not env.record["reproduction"]
    assert all("unknown-command" not in cmd for cmd, _, _ in backend.calls)
    assert env.gate(work, base, None)["status"] == "skipped"


@pytest.mark.parametrize("workflow_shell,bash_available", [("bash", True), ("sh", True), ("bash", False)])
def test_agent_continues_after_failure_with_the_step_environment(trial, tmp_path, workflow_shell, bash_available):
    sh = shutil.which("sh")
    if not sh:
        pytest.skip("A POSIX shell is needed for the shell-backed fake")
    env, _, spec, work, _, _ = trial
    env.spec = spec | dict(repro_env={"MODE": "scoped"}, repro_shell=workflow_shell, repro_working_directory="pkg")
    env.prepend_path = ["/opt/tools/bin"]
    script = "false\nfalse | true\nprintf '%s\\n' \"$?:$MODE:${PATH%%:*}\"\n"
    if bash_available:
        script += 'test -n "$BASH_VERSION"'
    cmd = env.agent_command(script).replace("/tmp/noema-", shlex.quote(tmp_path.as_posix()) + "/noema-")
    if not bash_available:
        cmd = cmd.replace("/bin/bash", "/no-such-interpreter")
    run = subprocess.run([sh, "-c", cmd], cwd=work, capture_output=True, text=True, timeout=15)
    assert (run.returncode, run.stdout, run.stderr) == (0, "0:scoped:/opt/tools/bin\n", "")


@pytest.mark.parametrize("empty", [False, True])
def test_local_push_ref_and_multiline_output_reach_offline_reproduction(trial, tmp_path, monkeypatch, empty):
    sh = shutil.which("sh")
    if not sh:
        pytest.skip("A POSIX shell is needed for the shell-backed fake")
    from noema_ci.workflow.job_identity import locate_failure

    env, backend, _, work, base, _ = trial
    monkeypatch.setattr(local, "locate_failure", locate_failure)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setenv("TMPDIR", tmp_path.as_posix())
    git(work, "commit", "--allow-empty", "-m", "failed checkout")
    (work / ".git/shallow").write_text(base + "\n", encoding="ascii")
    base = git(work, "rev-parse", "HEAD")
    task_row = replace(task(base, "d" * 40), job_name="build", step_name="Check")
    payload = "alpha\n\n' double\" $(false) $HOME"
    producer = (
        "printf '%s\\r\\n' 'Items<<END' 'alpha' '' "
        + shlex.quote(payload.splitlines()[-1])
        + " 'END' >> \"$GITHUB_OUTPUT\""
    )
    ref = "${{ github.event.pull_request.base.ref || github.ref_name }}"
    output = "${{ steps.inventory.outputs.items }}"
    steps = [
        {
            "name": "Fetch",
            "run": 'git fetch --depth=1 origin "$TARGET" && test "$(git rev-parse FETCH_HEAD)" = "$(git rev-parse HEAD)"',
        },
        {"id": "inventory", "run": ":" if empty else producer},
        {
            "name": "Check",
            "if": "steps.Inventory.outputs.Items != ''",
            "env": {"ITEMS": output},
            "run": f'printf \'%s\' "{output}" > actual\ntest "$(cat actual)" = "$ITEMS"\necho "{LINT}"\nexit 1',
        },
    ]
    cfg = {"jobs": {"build": {"runs-on": "ubuntu-latest", "env": {"TARGET": ref}, "steps": steps}}}
    (tmp_path / "workflows/fixture.yml").write_text(json.dumps(cfg), encoding="utf-8")
    offline = []

    def run(container, cmd, timeout, *, network=False):
        assert network is backend.connected
        cmd = cmd.replace("/tmp/noema-", shlex.quote(tmp_path.as_posix()) + "/noema-")
        result = subprocess.run([sh, "-c", cmd], cwd=work, capture_output=True, timeout=timeout)
        if not network:
            offline.append((work / "actual").read_bytes().decode())
        return result.returncode, (result.stdout + result.stderr).decode()

    backend.run = run
    env.prepare(task_row, work, tmp_path, get_adapter("python"), dossier=build_dossier(task_row, [("build", LINT)]))
    assert env.record["status"] == ("not_reproduced" if empty else "reproduced"), env.record
    assert all(s["exit_code"] == 0 for s in env.record["setup"])
    assert not backend.connected and offline == ([] if empty else [payload, payload])
    assert git(work, "rev-parse", "refs/remotes/origin/" + env.spec["env"]["TARGET"]) == base
    assert git(work, "ls-remote", "--heads", "origin").splitlines() == [
        base + "\trefs/heads/" + env.spec["env"]["TARGET"]
    ]


def test_unknown_output_producer_and_branch_comparison_remain_unknown(tmp_path):
    steps = [
        {"if": "env.TARGET == 'noema-eval/local-replay'", "run": "conditional"},
        {"name": "Check", "run": 'echo "${{ steps.later.outputs.item }}"'},
        {"id": "later", "run": "producer"},
    ]
    text = json.dumps(
        {
            "jobs": {
                "build": {
                    "runs-on": "ubuntu-latest",
                    "env": {"TARGET": "${{ github.ref_name }}"},
                    "steps": steps,
                }
            }
        }
    )
    row = replace(task("a" * 40, "b" * 40), job_name="build", step_name="Check")
    spec = local.plan_environment(row, text, get_adapter("python"), tmp_path)
    assert spec["blockers"] == ["conditional step", "unresolved expression: ${{ steps.later.outputs.item }}"]
    assert "output_env" not in spec
