# Noema CI

**An LLM agent that repairs failing GitHub Actions runs behind deterministic safety gates, and learns reusable skills only from CI-verified fixes.**

Noema CI takes a failed CI job and its log, reproduces the failure in a local container, lets a tool-using agent propose a fix under strict budgets, and accepts that fix only if it survives a fixed sequence of checks that code, not the model, enforces: anti-cheating rules, a network-isolated local gate, a blind two-stage review, and a real GitHub Actions run. Fixes that pass everything become candidate skills that can help later failures, scoped per repository and promoted across repositories only on independent evidence.

Python projects get the full repair pipeline. The project is evaluated by chronological replay on [CI-Repair-Bench](https://huggingface.co/datasets/ci-benchmark-user/ci-repair-bench) failures with a preregistered paired experiment.

## Highlights

- **Completion is decided by code, not by the model.** The agent can only *propose* a fix. Whether it counts is decided by the gate sequence: policy rules → inner loop → review → outer CI. The agent's own claim of success is never trusted.
- **Real CI as the final judge.** Candidate patches are pushed to evaluation forks and judged by the project's own GitHub Actions workflow, with runner labels pinned and the trigger rewritten to a replay push.
- **Anti-cheating by construction.** Deleting tests, adding `skip`/`xfail`, or editing `.github/workflows/` is rejected outright; edited test expectations, lint suppressions and test-config changes are allowed but flagged for a human.
- **Local reproduction derived from the workflow.** The failing job is located in the archived workflow (matrix, `if:` conditions and `${{ }}` expressions evaluated), turned into a container setup plan and a reproduction command, and replayed with the network cut before the fix is tested.
- **Blind review.** A reviewer with a fresh context first judges the diff from the evidence alone; its verdict is stored write-once before it ever sees the repair agent's hypothesis.
- **Skills learned only from verified fixes.** Extraction runs only after a fix has passed every gate, including two consecutive real CI passes; retrieval is restricted to skills whose source failure is strictly earlier in time.
- **Experiment hygiene.** Isolated workspaces and containers per task, resumable runs, cost ceilings, secret redaction in every artifact, and statistics fixed before looking at test-set results.

## Architecture

```mermaid
flowchart LR
    A[Failed GitHub Actions job<br/>log + workflow + commit] --> B[Failure dossier<br/>clean, redact, extract signature]
    B --> C{Triage<br/>rule cascade}
    C -->|code / env-persistent| D[Local environment<br/>plan from workflow,<br/>reproduce in container]
    C -->|flaky / unknown / transient| R1[Diagnosis report]
    D --> E[Repair agent<br/>hypothesis-driven, tool sandbox,<br/>multi-budget]
    S[(Skill library<br/>repo + global scopes)] -.retrieve, time-ordered.-> E
    E --> G1[Policy gate<br/>anti-cheating rules]
    G1 --> G2[Inner loop<br/>offline repro + related tests]
    G2 --> G3[Review agent<br/>blind, then compare]
    G3 --> G4[Outer loop<br/>real CI on evaluation fork]
    G1 -. reject with reason .-> E
    G2 -. fail with evidence .-> E
    G3 -. reject with reason .-> E
    G4 -. CI failure .-> E
    G4 -->|passes twice| L[Skill learning<br/>extract, scope, lifecycle]
    L --> S
    G4 --> O[result.json / state.json /<br/>trace.jsonl / patch.diff]
```

## The repair flow

1. **Dossier.** The job log is cleaned (runner noise, ANSI, timestamps), secrets and host paths are redacted, the primary error is extracted, and a failure signature is computed. The dossier is rendered within a token budget.
2. **Triage.** A cascade from cheap to expensive evidence classifies the failure as `code`, `env-transient`, `env-persistent`, `flaky` or `unknown`. Each step may answer "uncertain". Offline experiments record triage without filtering, so results are reported both with and without triage routing.
3. **Local environment.** The adapter reads the archived workflow, finds the failing job and step, evaluates the expressions that decide which steps run, and plans a Docker image, setup commands and a reproduction command. Steps that cannot be reproduced locally become explicit blockers instead of guesses. Setup runs with network access; reproduction and gates run with the network disconnected.
4. **Repair.** The agent works one hypothesis at a time: it records a hypothesis (with expected change scope) before each attempt and must record new evidence when it abandons one. Tools are limited to reading, searching, editing inside the workspace (never `.github/workflows/`), running commands in the container, running related tests, querying skills and finishing. It has no git push, no host shell and no network. Budgets cap model calls, gate rounds, cost, wall time, outer CI runs and hypothesis changes. When it gives up, the agent submits nothing and writes a report instead.
5. **Gates.** Each rejection goes back to the agent with concrete new information. If two consecutive rounds fail with identical errors, the attempt stops.
6. **Output.** Every task writes `result.json`, `state.json`, `trace.jsonl` and `patch.diff`. Diffs are always recomputed from the working tree with git, never taken from the model.

## Safety and anti-cheating design

| Layer | What it enforces |
|---|---|
| Policy gate | Rejects deleted tests or test cases, new `skip` / `xfail` / disable markers, and edits under `.github/workflows/`. Flags edited test expectations, lint suppressions (`# noqa`, `# type: ignore`) and test or lint configuration for human review. |
| Scope check | Code compares the diff with the hypothesis's declared change scope and flags files outside it. |
| Inner loop | Runs the reproduction command and related tests (import graph ∪ name matching, capped) on baseline and candidate inside a network-isolated container. A test that passes on baseline but fails on candidate blocks the fix. Changes to dependency manifests skip the offline gate rather than reinstalling with network access. |
| Review agent | Stage one is blind: fresh context, only the dossier, diff and test evidence, and a verdict stored write-once. Stage two shows the hypothesis and asks for agreement. Disagreements are flagged for a human, not reconciled by the model. |
| Outer loop | Real GitHub Actions on an evaluation fork is the final verdict. The agent never holds the GitHub token; pushing and observing are done by pipeline code. |
| Artifacts | Credentials and host paths are redacted from logs, prompts, traces and reports. |

## Skill library

- **Format.** A skill is a Markdown file with structured frontmatter: the failure signature it addresses, variable terms, the fix procedure, how to verify it, forbidden shortcuts, provenance and usage statistics.
- **Learning gate.** A skill is extracted only from fixes that were reproduced first, passed the policy gate, and passed real CI twice (in offline replay, the same candidate is pushed again to a fresh branch).
- **Retrieval.** An exact signature match dominates the score, and shared variable terms add to it. The top candidates' summaries go to the model, which selects which skills to load in full.
- **Lifecycle.** New skills start as `candidate`. Helping fix a later failure promotes a skill to `active`; repeated use without a fix retires it.
- **Scopes.** Skills apply only to the repository that produced them. A skill becomes global after it has independently helped a second repository.
- **No time leakage.** During replay, a failure can use only skills whose source failure has a strictly earlier failing-commit date.

## Evaluation design

Evaluation replays CI-Repair-Bench failures in chronological order. Every task gets an isolated workspace and container, and the outer loop runs against evaluation forks. The design is preregistered in [`SRS.md`](SRS.md) (FR-EVAL) and [`decisions.md`](decisions.md), and was fixed before any repair ran on the test split.

- **Arms.** `no-skill`, `repo-skill` (per-repository library) and `layered-skill` (repository plus global library). The arms differ only in skill settings, and each skill arm learns only from fixes that passed every gate within that arm.
- **Primary comparison.** `no-skill` vs `layered-skill` on repair success rate, tested with an exact McNemar test at p < 0.05. The other pairs are exploratory.
- **Robustness.** The report includes repository-clustered bootstrap confidence intervals, per-repository macro averages, a task-level sign-flip permutation test, and a leave-one-out reanalysis that drops each of the three largest repositories. If McNemar is significant but the clustered interval includes zero, or dropping one repository flips the result, the conclusion is reported as not robust to repository clustering.
- **Secondary metrics.** Cost per task and time to repair are declared in advance.
- **Validity checks before the main run.**
  - Reference fixes are re-run through today's CI to confirm they still pass.
  - Unfixed failing commits are confirmed to still fail.
  - A container-free environment check measures which tasks can be reproduced locally.
- **Model selection.** The main-experiment model was chosen on the development split only, by a rule fixed in advance (target success band 30–60%), to avoid ceiling and floor effects. The selection record is in `SRS.md` §4.13.

## Results

Results will be published after the preregistered main experiment completes.

## Quick start

Requires Python 3.10+, Git, and Docker for local reproduction.

```bash
git clone https://github.com/Lwindsy/Noema-CI.git
cd Noema-CI
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m pytest
```

The pinned Noema runtime is installed automatically from GitHub. To develop against a local checkout of Noema, run `pip install -e ../Noema` after installing this package.

```bash
noema-ci import-crb --out local-data/crb/import        # download and import CI-Repair-Bench
noema-ci dossier --import-dir local-data/crb/import --task <task-id>
noema-ci triage  --import-dir local-data/crb/import --task <task-id>
noema-ci --help                                         # all subcommands
```

## Reproducing the experiments

Each command takes `--help`. A replay run is driven by a JSON configuration: split, arm, models, budgets, cost ceiling and the evaluation-forks plan. Model and GitHub credentials are read from the environment variables that the configuration names.

| Step | Command |
|---|---|
| Prepare evaluation forks | `noema-ci forks plan` / `apply` / `check` |
| Check that reference fixes still pass CI | `noema-ci pilot sample` / `preflight` / `run` / `report` |
| Dataset validity sweep | `noema-ci validity run` / `report` |
| Baseline step outcomes for replay | `noema-ci validity steps --results <results.jsonl> --out <import-dir>/baseline_steps` |
| Container-free environment check | `noema-ci replay envcheck --config ... --import-dir ... --out ... --workspace-root ...` |
| Replay one arm (resumable) | `noema-ci replay run --config ... --import-dir ... --out ... --workspace-root ...` |
| Paired statistics | `python -m noema_ci.eval.ci_stats <baseline-run> <comparison-run>... --import-dir ... --out ...` |

Re-running the same command resumes and skips tasks that already have results. Docker-backed tests are skipped unless `NOEMA_CI_DOCKER_TESTS=1` is set.

## Repository layout

```
src/noema_ci/
  cli.py            noema-ci command line
  fileio.py, locks.py, redact.py
  adapters/         language adapters (Python): log parsing, signatures, policy patterns, env planning
  workflow/         GitHub Actions workflow parsing and expression evaluation
  bench/            CI-Repair-Bench task records and import
  github/           GitHub API client and evaluation-fork management
  diagnosis/        log cleaning, signatures, dossiers, triage
  environment/      workspaces, worktree diffs, local reproduction environment
  repro/            Docker reproduction backend
  repair/           repair session, tools, review, policy, fix state and the per-task flow
  skills/           skill store, retrieval, learning, lifecycle and replay integration
  experiment/       pilot, validity checks, outer CI loop and gate, replay configuration
  eval/             replay runner and paired statistics
tests/              unit tests (no network, no model calls; Docker tests opt-in)
SRS.md, decisions.md, Research/   design documents (Chinese)
```

## Relationship to Noema

Noema CI is built on [Noema](https://github.com/Lwindsy/Noema), a Python agent runtime with tool calling, permissions, structured context folding, Skills, MCP and sub-agents. Noema CI imports the runtime as a pinned dependency and keeps every CI-specific component in this repository: the dossier, triage, adapters, reproduction, gates, review, skill library and evaluation. The code was developed inside Noema and moved here with its full git history.

## Documentation

The design documents are written in Chinese.

| Document | Contents |
|---|---|
| [`SRS.md`](SRS.md) | Software requirements specification: scope, functional requirements, data formats, metrics, preregistered evaluation, milestones |
| [`decisions.md`](decisions.md) | Architecture decision records: context, options considered, rationale and costs |
| [`Research/01-literature-review.md`](Research/01-literature-review.md) | Survey of related papers and datasets |
| [`Research/02-audit.md`](Research/02-audit.md) | Independent audit of the survey |
