"""Collect step outcomes from failed baseline jobs for offline replay."""

import json
import re
from pathlib import Path

from noema_ci.fileio import artifact_path, atomic_write, compact_json
from noema_ci.github.github_api import ADMIN_ENV, DEFAULT_ORG, EVAL_ENV, APIError, GitHubAPI, repository, role_token

STEP_FIELDS = ("number", "name", "status", "conclusion")


def _positive_id(value):
    return type(value) is int and value > 0


def _eval_repo(value):
    if not isinstance(value, str) or repository(value).split("/")[0].casefold() != DEFAULT_ORG:
        raise ValueError("Expected an evaluation repository")
    return value


def _validate(data, task_id):
    try:
        if set(data) != {"task_id", "run_id", "repository", "jobs"}:
            raise ValueError
        if data["task_id"] != task_id or not _positive_id(data["run_id"]):
            raise ValueError
        _eval_repo(data["repository"])
        if not isinstance(data["jobs"], list) or not data["jobs"]:
            raise ValueError
        for job in data["jobs"]:
            if not _positive_id(job["id"]) or not isinstance(job["name"], str) or job["conclusion"] != "failure":
                raise ValueError
            if set(job) != {"id", "name", "conclusion", "steps"} or not isinstance(job["steps"], list):
                raise ValueError
            for step in job["steps"]:
                if not (
                    set(step) == set(STEP_FIELDS)
                    and _positive_id(step["number"])
                    and isinstance(step["name"], str)
                    and isinstance(step["status"], str)
                    and isinstance(step["conclusion"], (str, type(None)))
                ):
                    raise ValueError
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Invalid baseline steps record") from exc
    return data


def read_baseline_steps(import_dir, task_id):
    """Read the recorded baseline steps, or return None if they have not been collected."""
    path = artifact_path(Path(import_dir), "baseline_steps", task_id, ".json")
    try:
        return _validate(json.loads(path.read_bytes()), task_id)
    except FileNotFoundError:
        return None
    except ValueError as exc:
        raise ValueError("Invalid baseline steps file") from exc


def _collect(task_id, baseline, jobs, api):
    url = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/actions/runs/[0-9]+", baseline["actions_url"])
    if not url:
        raise ValueError("Invalid baseline Actions URL")
    repo = _eval_repo(url[1])
    runs = {run["id"] for run in baseline["runs"] if _positive_id(run["id"])}
    run_id = None
    collected = []
    for job in jobs:
        job_id = job["id"]
        if not runs or not _positive_id(job_id):
            raise ValueError("Missing baseline run or job ID")
        detail = api.request("GET", f"/repos/{repo}/actions/jobs/{job_id}")
        if (
            detail["id"] != job_id
            or detail["run_id"] not in runs
            or (run_id is not None and detail["run_id"] != run_id)
        ):
            raise ValueError("Job does not belong to the recorded baseline run")
        run_id = detail["run_id"]
        if not isinstance(detail["steps"], list):
            raise ValueError("Invalid job steps")
        steps = [{key: step[key] for key in STEP_FIELDS} for step in detail["steps"]]
        collected.append(dict(id=job_id, name=job["name"], conclusion=job["conclusion"], steps=steps))
    return _validate(dict(task_id=task_id, run_id=run_id, repository=repo, jobs=collected), task_id)


def collect(results, out, api):
    out.mkdir(parents=True, exist_ok=True)
    counts = dict(total=0, written=0, jobs=0, no_failed_jobs=0, errors=0)
    with results.open("rb") as stream:
        for line in stream:
            counts["total"] += 1
            try:
                row = json.loads(line)
                task_id = row["task_id"]
                path = artifact_path(out, "", task_id, ".json")
                if task_id.casefold() == "summary":
                    raise ValueError("Reserved output name")
                if path.is_file():
                    continue
                baseline = row["baseline"] or {}
                if not isinstance(baseline, dict):
                    raise ValueError("Invalid baseline record")
                jobs = [job for job in baseline.get("jobs") or [] if job["conclusion"] == "failure"]
                if not jobs:
                    counts["no_failed_jobs"] += 1
                    continue
                data = _collect(task_id, baseline, jobs, api)
                atomic_write(path, (compact_json(data) + "\n").encode())
                counts["written"] += 1
                counts["jobs"] += len(jobs)
            except (APIError, KeyError, TypeError, ValueError, OSError):
                counts["errors"] += 1
    summary = compact_json(counts)
    atomic_write(out / "summary.json", (summary + "\n").encode())
    print(summary)


def register_cli(actions):
    parser = actions.add_parser("steps", help="Collect failed baseline job steps")
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--token-env", default=EVAL_ENV)


def run(args):
    collect(args.results, args.out, GitHubAPI(role_token(args.token_env, forbidden=ADMIN_ENV)))
