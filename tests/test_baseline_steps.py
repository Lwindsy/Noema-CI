import json

import pytest

from noema_ci import cli
from noema_ci.experiment import baseline_steps as steps
from noema_ci.github.github_api import GitHubAPI

REPO = "noema-ci-eval/project"
URL = f"https://github.com/{REPO}/actions/runs/12"
JOBS = {i: dict(id=i, name=f"private-job-{i}", conclusion="failure") for i in range(1, 5)}
STEPS = [
    dict(number=4, name="later", status="completed", conclusion="skipped"),
    dict(number=1, name="earlier", status="completed", conclusion="failure"),
]


def row(task_id, jobs, url=URL):
    return dict(
        task_id=task_id,
        baseline=dict(runs=[dict(id=12)], actions_url=url, jobs=jobs),
        fix=dict(runs=[dict(id=73)], actions_url=URL, jobs=[JOBS[4]]),
    )


def test_cli_collects_only_failed_baseline_jobs_and_resumes(tmp_path, monkeypatch, capsys):
    results, out = tmp_path / "input", tmp_path / "baseline_steps"
    calls = []

    def exchange(method, path, payload, token, timeout):
        assert method == "GET" and payload is None and token == "synthetic-token"
        assert path in {f"/repos/{REPO}/actions/jobs/{i}" for i in (1, 2, 3)}
        job_id = int(path.rsplit("/", 1)[1])
        calls.append(job_id)
        if job_id == 3:
            return 404, {}, {}
        return 200, {}, dict(id=job_id, run_id=12, steps=[s | {"started_at": "unused"} for s in STEPS])

    monkeypatch.setenv("FIXTURE_STEPS_TOKEN", "synthetic-token")
    monkeypatch.setattr(steps, "GitHubAPI", lambda token: GitHubAPI(token, exchange=exchange))
    done = row("private-task", [JOBS[1], JOBS[4] | {"conclusion": "success"}, JOBS[2]])
    records = [
        row("outside", [JOBS[4]], URL.replace(REPO, "other/project")),
        row("no-failure", []),
        row("partial", [JOBS[1], JOBS[3]]),
        done,
    ]
    results.write_text("\n".join(map(json.dumps, records)), encoding="utf-8")
    args = ["validity", "steps", "--results", str(results), "--out", str(out), "--token-env", "FIXTURE_STEPS_TOKEN"]
    assert cli.main(args) == 0
    assert calls == [1, 3, 1, 2]
    summary = dict(total=4, written=1, jobs=2, no_failed_jobs=1, errors=2)
    assert capsys.readouterr().out.splitlines() == [steps.compact_json(summary)]
    assert json.loads((out / "summary.json").read_bytes()) == summary
    assert {p.name for p in out.iterdir()} == {"summary.json", "private-task.json"}
    assert steps.read_baseline_steps(tmp_path, "private-task") == dict(
        task_id="private-task", repository=REPO, run_id=12, jobs=[JOBS[i] | {"steps": STEPS} for i in (1, 2)]
    )
    calls.clear()
    results.write_text(json.dumps(done), encoding="utf-8")
    assert cli.main(args) == 0 and not calls
    assert json.loads(capsys.readouterr().out) == dict(total=1, written=0, jobs=0, no_failed_jobs=0, errors=0)


def test_job_from_another_run_is_never_saved(tmp_path, capsys):
    results = tmp_path / "input"
    results.write_text(json.dumps(row("private-task", [JOBS[1]])), encoding="utf-8")
    api = GitHubAPI(exchange=lambda *_: (200, {}, dict(id=1, run_id=73, steps=STEPS)))
    steps.collect(results, tmp_path / "out", api)
    assert json.loads(capsys.readouterr().out)["errors"] == 1
    assert not (tmp_path / "out/private-task.json").exists()


@pytest.mark.parametrize(
    "invalid",
    [
        b"not-json",
        json.dumps(
            dict(task_id="x", run_id=12, repository=REPO, jobs=[JOBS[1] | {"steps": [STEPS[0] | {"extra": 1}]}])
        ).encode(),
        b"[]",
        json.dumps(dict(task_id="x", run_id=12, repository=REPO, jobs=[JOBS[1]])).encode(),
        json.dumps(dict(task_id="x", run_id=12, repository=REPO, jobs=[JOBS[1] | {"steps": [{"number": 1}]}])).encode(),
    ],
)
def test_reader_missing_and_invalid(tmp_path, invalid):
    assert steps.read_baseline_steps(tmp_path, "x") is None
    directory = tmp_path / "baseline_steps"
    directory.mkdir()
    (directory / "x.json").write_bytes(invalid)
    with pytest.raises(ValueError, match="Invalid baseline steps"):
        steps.read_baseline_steps(tmp_path, "x")
