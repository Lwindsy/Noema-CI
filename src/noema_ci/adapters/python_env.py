"""Derive a Python reproduction specification from a located workflow failure."""

import re
import shlex
from copy import copy
from itertools import product
from pathlib import Path

from ..experiment.outer_loop import rewrite_runners
from ..repro.docker import DEFAULT_IMAGE, WORKDIR
from ..workflow.actions_expression import EXPRESSION_TOKEN, UNKNOWN, KnownPrefix, Partial
from ..workflow.job_identity import (
    DEFAULT_RUNNER_MAP,
    EXPRESSION_PATTERN,
    REPLAY_BRANCH_PREFIX,
    REPLAY_EVENT,
    _step_index,
    evaluate_condition,
    mapped_job_name,
    normalize_job_name,
    parse_workflow,
    render_value,
)
from .python_policy import tomllib

_SKIP = {
    "actions/checkout",  # The failure checkout is already mounted.
    "actions/cache",  # Start with a cold dependency cache.
    "actions/cache/restore",  # A cold run restores no cache entries.
    "actions/cache/save",  # Saving a cache affects future jobs only.
    "actions/upload-artifact",  # Publishing a copy does not install anything.
}
_UV_CACHE = set(
    """enable-cache cache-dependency-glob restore-cache save-cache cache-suffix cache-local-path
                   prune-cache cache-python ignore-nothing-to-cache""".split()
)
_PIP = "python -m pip install "
_LOCAL_BRANCH = REPLAY_BRANCH_PREFIX + "local-replay"
_OUTPUT_PATH = r"steps\.([a-z_][\w-]*)\.outputs\.([a-z_][\w-]*)"
_OUTPUT_EXPR = r"\$\{\{\s*" + _OUTPUT_PATH + r"\s*\}\}"
# A complete data argument to the first simple command. Other shell contexts remain unresolved.
_OUTPUT_ARG = re.compile(
    r"""\A(\s*[\w./-]+(?:[ \t]+(?:[\w./%-]+|'[^'\n]*'))*[ \t]+)"(""" + _OUTPUT_EXPR + r""")"(?=\s|$|[|;&])""",
    re.I,
)


class _MappedRef(str):
    """A rendered field containing a local substitute for an unobserved push ref."""


def _inside(repo, relative):
    root = Path(repo).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("path outside checkout")
    return path


def _toml(repo, relative):
    if repo is None or not (path := _inside(repo, relative)).is_file():
        return {}
    if tomllib is None:
        raise ValueError("TOML version discovery unavailable")
    with path.open("rb") as stream:
        return tomllib.load(stream)


def _install(package, version):
    if version and version != "latest":
        if re.fullmatch(r"\d+(?:\.\d+)+(?:[ab]|rc)?\d*", version):
            version = "==" + version
        elif not re.fullmatch(r"(?:(?:==|~=|!=|[<>]=?)\s*\d[\w.*-]*\s*,?\s*)+", version):
            raise ValueError("unsupported version: " + version)
        package += version
    return _PIP + "--upgrade " + shlex.quote(package)


def _uv(inputs, repo):
    directory = inputs.pop("working-directory", ".") or "."
    if directory == WORKDIR or directory.startswith(WORKDIR + "/"):
        directory = directory[len(WORKDIR) :].lstrip("/") or "."
    if Path(directory).is_absolute() or ".." in Path(directory).parts:
        raise ValueError("unsupported input: working-directory")
    versions = inputs.pop("version", "")
    python = inputs.pop("python-version", "")
    if inputs.pop("activate-environment", "false").lower() != "false":
        raise ValueError("unsupported input: activate-environment")
    if inputs:
        raise ValueError("unsupported input: " + ", ".join(sorted(inputs)))
    if not versions:
        relative = Path(directory)
        if repo is not None and _inside(repo, relative / "uv.toml").is_file():
            settings = _toml(repo, relative / "uv.toml")
        else:
            settings = _toml(repo, relative / "pyproject.toml").get("tool", {}).get("uv", {})
        versions = settings.get("required-version", "")
    return _install("uv", versions), directory, python


def _black(inputs, ref, repo):
    if inputs["use_pyproject"] != "false" or inputs["output-file"]:
        raise ValueError("unsupported input: " + ("output-file" if inputs["output-file"] else "use_pyproject"))
    version = inputs["version"]
    package = "black[colorama,jupyter]" if inputs["jupyter"] == "true" else "black[colorama]"
    if version or re.fullmatch(r"\d+\.\d+\.\d+", ref):
        install = _install(package, version or ref)
    else:
        install = _PIP + shlex.quote(f"{package} @ git+https://github.com/psf/black.git@{ref}")
    args = inputs["black_args"] or (inputs["options"] + " " + inputs["src"])
    return [install], shlex.join(["black", *shlex.split(args)])


def _ruff(inputs, ref, repo):
    src = inputs["src"].split()
    if any(re.search(r"[*?\[\]]", path) for path in src):
        raise ValueError("unsupported input: src glob")
    version = inputs["version"]
    if not version and repo is not None and src:
        path = _inside(repo, src[0])
        root = Path(repo).resolve()
        while path.is_relative_to(root):
            project = _inside(root, path / "pyproject.toml")
            if project.is_file():
                data = _toml(root, project.relative_to(root))
                deps = data.get("project", {})
                groups = [
                    deps.get("dependencies", []),
                    *deps.get("optional-dependencies", {}).values(),
                    *data.get("dependency-groups", {}).values(),
                ]
                poetry = data.get("tool", {}).get("poetry", {})
                for group in [poetry, *poetry.get("group", {}).values()]:
                    constraint = group.get("dependencies", {}).get("ruff")
                    if isinstance(constraint, str):
                        groups.append(["ruff " + constraint])
                version = next(
                    (
                        s[4:].strip()
                        for group in groups
                        for s in group
                        if isinstance(s, str) and re.match(r"^ruff(?=[\s=~!<>^])", s, re.I)
                    ),
                    "",
                )
                break
            path = path.parent
    return [_install("ruff", version)], shlex.join(["ruff", *inputs["args"].split(), *src])


_SPELL_OPTIONS = dict(
    builtin="--builtin",
    config="--config",
    exclude_file="--exclude-file",
    ignore_words_file="--ignore-words",
    ignore_words_list="--ignore-words-list",
    uri_ignore_words_list="--uri-ignore-words-list",
    skip="--skip",
)


def _codespell(inputs, ref, repo):
    url = f"https://raw.githubusercontent.com/codespell-project/actions-codespell/{ref}/requirements.txt"
    args = ["codespell", "--count"]
    for key in ("check_filenames", "check_hidden"):
        if inputs[key]:
            args.append("--" + key.replace("_", "-"))
    for key, flag in _SPELL_OPTIONS.items():
        if inputs[key]:
            args.extend([flag, inputs[key]])
    command = shlex.join(args)
    if inputs["path"]:
        command = "targets=" + shlex.quote(inputs["path"]) + "; " + command + " $targets"
    return [_PIP + "-r " + shlex.quote(url)], command


def _typos(inputs, ref, repo):
    prefix = ""
    if re.fullmatch(r"[0-9a-fA-F]{40}", ref):
        source = f"https://raw.githubusercontent.com/crate-ci/typos/{ref}/action/entrypoint.sh"
        # Read the release number as data. A changed entrypoint without one literal version fails setup.
        extract = r"import re,sys; v, = re.findall(r'^[ \t]*VERSION=(\d+\.\d+\.\d+)[ \t]*$', sys.stdin.read(), re.M); print(v)"
        prefix = (
            f'entry=$(curl -fsSL "{source}") && version=$(printf "%s" "$entry" | python -c {shlex.quote(extract)}) && '
        )
        ref = "v${version}"
    elif not re.fullmatch(r"v\d+\.\d+\.\d+", ref):
        raise ValueError("typos release tag or action pin required")
    url = f"https://github.com/crate-ci/typos/releases/download/{ref}/typos-{ref}-$(uname -m)-unknown-linux-musl.tar.gz"
    install = prefix + (
        f'archive=$(mktemp) && curl -fsSL "{url}" -o "$archive" && mkdir -p "$HOME/.local/bin"'
        ' && tar -xzf "$archive" -C "$HOME/.local/bin" ./typos && rm "$archive"'
    )
    args = []
    for key in ("isolated", "write_changes"):
        if inputs[key] == "true":
            args.append("--" + key.replace("_", "-"))
    if inputs["config"]:
        args.extend(["--config", inputs["config"]])
    command = ("typos $targets " + shlex.join(args)).rstrip()
    run = "targets=" + shlex.quote(inputs["files"] or ".") + "; " + command
    if inputs["write_changes"] == "true":
        run += " --format json >/dev/null || true\n" + command
    return [install], run


def _pre_commit_hooks(words, prefix=("pre-commit",), *, literal=False):
    hooks = [*prefix, "install-hooks"]
    for i, word in enumerate(words):
        if literal and word == "--":
            break
        if word in ("-c", "--config") and i + 1 < len(words):
            config = words[i + 1]
        elif word.startswith("--config="):
            config = word.partition("=")[2]
        elif literal and word.startswith("-c"):
            config = word[2:].removeprefix("=")
        elif literal and word == "--config":
            return None
        else:
            continue
        if literal and (not config or any(c in config for c in "$*?[~`")):
            return None
        hooks.extend(["--config", config])
    return shlex.join(hooks)


# Split flat command lists at unquoted shell operators; leave quoted arguments intact for shlex.
_SHELL_BOUNDARY = re.compile(
    r"""'[^']*'|"(?:\\.|[^"\\])*"|\\.|(?<![^\s;&|])\#[^\n]*|&&|\|\||[;\n|]|[<>()&\x60'"]""", re.S
)


def _direct_hook_installs(script):
    # pipx run uses a cached tool environment. uv run and poetry run can create or sync a project environment.
    prefixes = (
        ["pre-commit"],
        ["python", "-m", "pre_commit"],
        ["python3", "-m", "pre_commit"],
        ["pipx", "run", "pre-commit"],
    )
    installs = []
    start = 0
    for match in _SHELL_BOUNDARY.finditer(script + "\n"):
        token = match[0]
        if token.startswith("\\") or (len(token) > 1 and token[0] in "'\""):
            continue
        if not token.startswith("#") and token not in ("\n", ";", "&&", "||", "|"):
            return []
        try:
            words = shlex.split(script[start : match.start()].replace("\\\n", ""))
        except ValueError:
            return []
        start = match.end()
        if not words:
            continue
        if (
            words[0]
            in {"cd", "pushd", "popd", ".", "source", "export", "if", "case", "for", "while", "until", "{", "function"}
            or "=" in words[0]
        ):
            return []
        for prefix in prefixes:
            if words[: len(prefix) + 1] == [*prefix, "run"]:
                args = words[len(prefix) + 1 :]
                install = _pre_commit_hooks(args, prefix, literal=True)
                if install and install not in installs:
                    installs.append(install)
                break
    return installs


# A command sequence ends with the offline check. Version-dependent actions build their plan from the ref.
_CHECKS = {
    "pre-commit/action": (
        dict(extra_args="--all-files"),
        (
            _PIP + "pre-commit",
            lambda inputs: _pre_commit_hooks(shlex.split(inputs["extra_args"])),
            lambda inputs: "pre-commit run --show-diff-on-failure --color=always " + inputs["extra_args"],
        ),
    ),
    "psf/black": (
        {
            "options": "--check --diff",
            "src": ".",
            "version": "",
            "jupyter": "false",
            "black_args": "",
            "use_pyproject": "false",
            "output-file": "",
            "summary": "true",
        },
        _black,
    ),
    "astral-sh/ruff-action": (dict(args="check", src=".", version=""), _ruff),
    "codespell-project/actions-codespell": (
        dict.fromkeys([*_SPELL_OPTIONS, "check_filenames", "check_hidden", "path"], ""),
        _codespell,
    ),
    "crate-ci/typos": (dict(files=".", isolated="false", write_changes="false", config=""), _typos),
}


def _composite(repo, uses):
    if repo is None:
        raise FileNotFoundError
    for filename in ("action.yml", "action.yaml"):
        path = _inside(repo, Path(uses) / filename)
        if path.is_file():
            action = parse_workflow(path.read_text(encoding="utf-8"), preserve_versions=True)
            runs = action.get("runs") if isinstance(action, dict) else None
            if not isinstance(runs, dict) or runs.get("using") != "composite":
                raise ValueError("not a composite action")
            return action.get("inputs", {}), runs["steps"]
    raise FileNotFoundError


def _shell_command(shell, command):
    if shell in ("", "sh"):
        return command
    if shell == "bash":
        return "bash --noprofile --norc -eo pipefail -c " + shlex.quote(command)
    if re.fullmatch(r"(?:bash|sh)(?:\s+(?:-[elux]+|--noprofile|--norc|-o\s+pipefail))*\s+\{0\}", shell):
        prefix = shlex.join(shell.split()[:-1])
        return (
            """script=$(mktemp) && trap 'rm -f "$script"' EXIT && printf '%s\\n' """
            + shlex.quote(command)
            + f' > "$script" && {prefix} "$script"'
        )
    raise ValueError(f"unsupported shell: {shell}")


def _pip_prefix(script):
    """Pre-install only complete, literal package-install lines preceding another command."""
    lines = script.strip().splitlines()
    installs = []
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not re.fullmatch(
            r"\s*(?:python3?\s+-m\s+pip|pip3?)\s+install\s+(?:(?:-U|--upgrade)\s+)?"
            r"[A-Za-z0-9][\w.-]*(?:==[\w.+-]+)?(?:\s+[A-Za-z0-9][\w.-]*(?:==[\w.+-]+)?)*\s*",
            line,
        ):
            return "\n".join(installs)
        installs.append(line)
    return ""


def _wayback_url(service):
    if not isinstance(service, dict) or not re.fullmatch(
        r"ghcr\.io/waleko/pypi-wayback(?::[\w][\w.-]{0,127})?", str(service.get("image", "")), re.ASCII
    ):
        return None
    ports = service.get("ports")
    if isinstance(ports, list) and len(ports) == 1:
        port = re.fullmatch(r"([0-9]{1,5}):8080", str(ports[0]))
        if port and 0 < int(port[1]) <= 65535:
            return f"http://localhost:{port[1]}"
    return None


def _record_miss(cache, step, action):
    if not step.get("id"):
        return
    inputs = step.get("with", {})
    # actions/cache leaves a miss unset, but reports false when the cache service is unavailable.
    values = ("", "false")
    if action == "actions/setup-python":
        if not inputs.get("cache"):
            values = ("",)
    elif action == "astral-sh/setup-uv":
        enabled = str(inputs.get("enable-cache", "auto")).lower()
        restore = str(inputs.get("restore-cache", True)).lower()
        if enabled == "false":
            values = ("",)
        elif enabled == "true" and restore == "true":
            values = ("false",)
    elif action not in ("actions/cache", "actions/cache/restore"):
        return
    cache[step["id"].casefold()] = values


def _cache_references(expr, cache):
    # Literal property paths may use dots or quoted subscripts. A dynamic subscript can select any matching ID.
    tokens = EXPRESSION_TOKEN.findall(str(expr).casefold())
    refs = set()
    for i, token in enumerate(tokens):
        if token != "steps" or (i and tokens[i - 1] == "."):
            continue
        path = []
        j = i + 1
        for _ in range(3):
            if tokens[j : j + 1] == ["."] and j + 1 < len(tokens):
                path.append(tokens[j + 1])
                j += 2
            elif (
                tokens[j : j + 1] == ["["]
                and j + 2 < len(tokens)
                and tokens[j + 1].startswith("'")
                and tokens[j + 2] == "]"
            ):
                path.append(tokens[j + 1][1:-1].replace("''", "'"))
                j += 3
            else:
                break
        if path[1:] == ["outputs", "cache-hit"][: len(path[1:])]:
            refs.update(cache.keys() if not path else cache.keys() & {path[0]})
    return sorted(refs)


def _with_misses(expr, cache, evaluate, unknown):
    static = evaluate(None)
    if static != unknown or not cache:
        return static, False
    refs = _cache_references(expr, cache)
    if not refs:
        return static, False
    # Leave large, ambiguous cross-products unresolved rather than guessing correlations between caches.
    if sum(len(cache[key]) > 1 for key in refs) > 8:
        return unknown, True
    results = set()
    for values in product(*(cache[key] for key in refs)):
        result = evaluate({key: {"outputs": {"cache-hit": value}} for key, value in zip(refs, values)})
        if result == unknown or (results and result not in results):
            return unknown, True
        results.add(result)
    return results.pop(), True


def _aligned_steps(baseline, job_name, steps, end, matrix, env):
    if not baseline or not job_name:
        return None

    def mapped(name):
        return mapped_job_name(normalize_job_name(name), DEFAULT_RUNNER_MAP)

    jobs = [job for job in baseline["jobs"] if mapped(job["name"]) == mapped(job_name)]
    if len(jobs) != 1 or jobs[0]["conclusion"] != "failure":
        return None
    rows = [
        r
        for r in jobs[0]["steps"]
        if r["name"] not in {"Set up job", "Initialize containers", "Stop containers", "Complete job"}
        and not r["name"].startswith(("Pre ", "Post "))
    ]
    if len(rows) != len(steps) or rows[end]["conclusion"] != "failure":
        return None
    previous = 0
    for step, row in zip(steps, rows):
        if (
            row["status"] != "completed"
            or row["number"] <= previous
            or _step_index([step], [row["name"]], matrix, env) != 0
        ):
            return None
        previous = row["number"]
    return [row["conclusion"] for row in rows]


def _planning_matrix(job, matrix):
    """Project the located row onto the literal matrix cells changed in the pushed workflow."""
    original = job.get("strategy", {}).get("matrix")
    source = getattr(matrix, "workflow_text", None)
    if not matrix or not isinstance(original, dict) or not source:
        return matrix
    pushed, edits, _ = rewrite_runners(source, DEFAULT_RUNNER_MAP)
    if not edits:
        return matrix
    rewritten = parse_workflow(pushed, preserve_versions=True)["jobs"][matrix.github["job"]]["strategy"]["matrix"]
    if original == rewritten:
        return matrix
    result = copy(matrix)
    for key in matrix:
        # The locator retains the selected YAML cell from its axis or include row. A value inferred
        # only from a display name has no literal cell for rewrite_runners to replace.
        axis = original.get(key)
        cells = list(zip(axis, rewritten[key], strict=True)) if isinstance(axis, list) else []
        if isinstance(original.get("include"), list):
            cells.extend(
                (old[key], new[key])
                for old, new in zip(original["include"], rewritten["include"], strict=True)
                if isinstance(old, dict) and key in old
            )
        if getattr(matrix, "partial", False):
            # Equal archived values can cease to agree after rewriting (e.g. an alias and a literal).
            possible = [new for old, new in cells if old == matrix[key]]
            if possible and any(value != possible[0] for value in possible):
                del result[key]
                continue
        for old, new in cells:
            if old is matrix[key] and old != new:
                result[key] = new
                break
    return result


def env_spec(workflow, repo, *, action_pins=None, baseline_steps=None, job_name=None, local_replay=False):
    """Describe the archived steps through the failure without executing them."""
    blockers = list(workflow["blockers"])
    spec = dict(
        image=DEFAULT_IMAGE,
        setup=[],
        env={},
        repro_command="",
        repro_env={},
        repro_working_directory=None,
        pypi_wayback=None,
        blockers=blockers,
        notes=[],
    )
    if blockers:
        return spec
    job = workflow["job"]
    matrix = _planning_matrix(job, workflow["matrix"])
    root, end = workflow["workflow"], workflow["step_index"]

    # Replay pushes a branch. Keep unobserved push payload fields unknown.
    github = dict(
        workspace=WORKDIR,
        event_name=REPLAY_EVENT,
        ref_type="branch",
        ref=KnownPrefix("refs/heads/" + REPLAY_BRANCH_PREFIX),
        ref_name=KnownPrefix(REPLAY_BRANCH_PREFIX),
        head_ref="",
        base_ref="",
        event=Partial(pull_request=None, inputs=None),
    )
    producers = {}
    output_env = {}
    named_outputs = {}

    def bind_output(step_id, key):
        source = producers.get(step_id.casefold())
        if source is None:
            return None
        source["output_id"] = step_id.casefold()
        address = (step_id.casefold(), key.casefold())
        if address not in output_env:
            name = f"NOEMA_REPLAY_OUTPUT_{len(output_env)}"
            while name in str(root) or name in output_env.values():
                name += "_"
            output_env[address] = name
        return output_env[address]

    def symbolic_env(env):
        if not spec.get("local_branch"):
            return env
        mapped = {_LOCAL_BRANCH: github["ref_name"], "refs/heads/" + _LOCAL_BRANCH: github["ref"]}
        return {
            key: mapped.get(value, UNKNOWN) if isinstance(value, _MappedRef) else value for key, value in env.items()
        }

    def private_secrets(expression):
        tokens = EXPRESSION_TOKEN.findall(expression)
        for i, token in enumerate(tokens):
            if token.lower() != "secrets" or (i and tokens[i - 1] == "."):
                continue
            tail = tokens[i + 1 : i + 4]
            if len(tail) >= 2 and tail[0] == ".":
                key = tail[1]
            elif len(tail) == 3 and tail[0] == "[" and tail[2] == "]" and tail[1].startswith("'"):
                key = tail[1][1:-1]
            else:
                continue
            if re.fullmatch(r"[\w-]+", key) and key.upper() != "GITHUB_TOKEN":
                yield key

    def step_context(bindings):
        if bindings is None:
            return dict(github=github, inputs={})
        inputs, action_path = bindings
        return dict(github=dict(github, action_path=action_path), inputs=inputs)

    def resolve(value, env, *, version=False, bindings=None, cache=None):
        if isinstance(value, dict):
            return {k: resolve(v, env, bindings=bindings, cache=cache) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v, env, bindings=bindings, cache=cache) for v in value]

        mapped = False

        def render_ref(value):
            nonlocal mapped
            mapped = True
            spec["local_branch"] = _LOCAL_BRANCH
            return value.prefix + _LOCAL_BRANCH.removeprefix(REPLAY_BRANCH_PREFIX)

        def render(part, steps=None):
            return render_value(
                part,
                matrix,
                symbolic_env(env),
                runner_os="Linux",
                **step_context(bindings),
                steps=steps,
                render_prefix=render_ref if local_replay else None,
            )

        if cache and isinstance(value, str):

            def substitute(match):
                expr = match[0]
                return _with_misses(expr, cache, lambda states: render(expr, states), expr)[0]

            text = EXPRESSION_PATTERN.sub(substitute, value)
        else:
            text = render(value)
        for expression in EXPRESSION_PATTERN.findall(text):
            secrets = list(private_secrets(expression))
            if secrets:
                blockers.extend(f"secret: {s}" for s in secrets)
            elif not version:
                blockers.append(f"unresolved expression: {expression}")
        return _MappedRef(text) if mapped else text

    if "container" in job:
        blockers.append("job container")
    for service, definition in job.get("services", {}).items():
        if service == "pypi_wayback":
            spec["pypi_wayback"] = _wayback_url(definition)
            if spec["pypi_wayback"] is not None:
                continue
        blockers.append(f"service: {service}")
    for key in ("services", "container"):
        if key in job:
            resolve(job[key], {})
    env = resolve(root.get("env", {}), {})
    env.update(resolve(job.get("env", {}), env))
    spec["env"] = env
    versions = set()
    defaults = {**root.get("defaults", {}).get("run", {}), **job.get("defaults", {}).get("run", {})}
    exports = {}
    observed = _aligned_steps(baseline_steps, job_name, job["steps"], end, matrix, env)
    contradiction = None

    def expand(step, observed_failure, inherited, bindings, depth, cache, step_index=None):
        scope = env | exports | inherited
        nonlocal contradiction

        def condition(expression):
            return _with_misses(
                expression,
                cache,
                lambda states: evaluate_condition(
                    expression, matrix=matrix, env=symbolic_env(scope), **step_context(bindings), steps=states
                ),
                None,
            )

        active = True
        outcome = observed[step_index] if observed is not None and step_index is not None else None
        if "if" in step and (not observed_failure or outcome is not None):
            active, local_condition = condition(step["if"])
            if local_condition:
                # A warm baseline cannot decide a condition that depends on a local cold cache.
                outcome = None
        if outcome is not None and active is not None and active != (outcome != "skipped"):
            contradiction = step_index
        if active is None and outcome is not None and not observed_failure:
            if outcome in ("success", "skipped") or (
                outcome == "failure" and condition(step.get("continue-on-error", False))[0] is True
            ):
                active = outcome != "skipped"
                spec["notes"].append(f"Used baseline observation for step {step_index + 1}: {outcome}.")
        if not observed_failure and active is not True:
            if active is None:
                blockers.append("conditional step")
                blockers.extend(f"secret: {s}" for s in private_secrets(str(step["if"])))
            return
        uses = step.get("uses", "")
        action = uses.partition("@")[0].lower()
        step_env = step.get("env", {})
        if not isinstance(step_env, dict):
            blockers.append("unresolved expression: " + str(step_env))
            return
        if not observed_failure and action in _SKIP:
            _record_miss(cache, step, action)
            return
        dynamic = {}
        if local_replay and observed_failure and bindings is None and "run" in step:
            for name, value in step_env.items():
                match = re.fullmatch(_OUTPUT_EXPR, str(value).strip(), re.I)
                if match and bind_output(match[1], match[2]):
                    named_outputs[name] = [match[1].casefold(), match[2].casefold()]
                    dynamic[name] = value
        scoped = (
            inherited
            | resolve({k: v for k, v in step_env.items() if k not in dynamic}, scope, bindings=bindings, cache=cache)
            | dynamic
        )
        overrides = exports | scoped
        scope = env | overrides
        if uses.startswith("./"):
            label = f"{'failed' if observed_failure else 'setup'} action: {uses}"
            try:
                if depth >= 8:
                    raise ValueError("composite depth limit")
                declared, steps = _composite(repo, uses)
                if not isinstance(steps, list) or not all(isinstance(s, dict) for s in steps):
                    raise ValueError("invalid composite steps")
                values = {k: v.get("default", "") for k, v in declared.items()}
                values.update(step.get("with", {}))
                nested = resolve(values, scope, bindings=bindings, cache=cache), WORKDIR + "/" + Path(uses).as_posix()
                nested_cache = {}
                for child in steps:
                    yield from expand(child, False, scoped, nested, depth + 1, nested_cache)
            except FileNotFoundError:
                blockers.append(label)
            except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as exc:
                blockers.append(f"{label} ({exc})")
            return

        # Conditions in later leaves must see exports before the final reproduction leaf is inferred.
        if action == "astral-sh/setup-uv":
            python = resolve(step.get("with", {}).get("python-version", ""), scope, bindings=bindings, cache=cache)
            if python:
                exports["UV_PYTHON"] = python
        yield step, scope, overrides, bindings, cache.copy()
        if not observed_failure:
            _record_miss(cache, step, action)

    def process(leaf, failed):
        step, scope, overrides, bindings, cache = leaf

        def field(value):
            return resolve(value, scope, bindings=bindings, cache=cache)

        def setup(command, directory=None, **options):
            name = field(step["name"]) if "name" in step else "Run " + command.partition("\n")[0]
            spec["setup"].append(dict(name=name, run=command, working_directory=directory, env=overrides, **options))

        uses = step.get("uses", "")
        action, _, ref = uses.partition("@")
        action = action.lower()
        for key, value in step.items():
            if key not in {"with", "env", "if", "run", "working-directory", "shell"}:
                field(value)
        inputs = dict(step.get("with", {}))
        if action == "actions/setup-python" and not failed:
            versions.add(
                resolve(inputs.pop("python-version", ""), scope, version=True, bindings=bindings, cache=cache).strip()
            )
            field(inputs)
            return
        if uses:
            label = f"{'failed' if failed else 'setup'} action: {uses}"
            try:
                if action == "astral-sh/setup-uv" and not failed:
                    install, directory, python = _uv(
                        field({k: v for k, v in inputs.items() if k not in _UV_CACHE}), repo
                    )
                    setup(install, directory if directory != "." else None)
                    if python:
                        versions.add(python.strip())
                    return
                if failed and action in _CHECKS:
                    supported, translate = _CHECKS[action]
                    unknown = inputs.keys() - supported.keys()
                    if unknown:
                        raise ValueError("unsupported input: " + ", ".join(sorted(unknown)))
                    values = supported | field(inputs)
                    for key, sha in (action_pins or {}).items():
                        owner_action, _, pinned_ref = key.partition("@")
                        if owner_action.lower() == action and pinned_ref == ref:
                            if not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
                                raise ValueError("invalid action pin")
                            ref = sha.lower()
                            spec["notes"].append(f"Using action pin {uses} at {ref}.")
                            break
                    if not re.fullmatch(r"[\w./-]+", ref):
                        raise ValueError("unsupported action ref")
                    if callable(translate):
                        installs, command = translate(values, ref, repo)
                    else:
                        *installs, command = [item(values) if callable(item) else item for item in translate]
                    for install in installs:
                        setup(install)
                    spec.update(repro_command=command, repro_env=overrides)
                    return
                field(inputs)
            except FileNotFoundError:
                pass
            except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as exc:
                label += f" ({exc})"
            blockers.append(label)
            return
        run_defaults = defaults if bindings is None else {}
        shell = field(step.get("shell", run_defaults.get("shell", "")))
        try:
            script = step["run"]
            if local_replay and failed and bindings is None and isinstance(script, str):
                match = _OUTPUT_ARG.match(script)
                if match and (variable := bind_output(match[3], match[4])):
                    script = match[1] + '"${' + variable + '}"' + script[match.end() :]
                predicate = str(step.get("if", "")).strip()
                if EXPRESSION_PATTERN.fullmatch(predicate):
                    predicate = predicate[3:-2].strip()
                guard = re.fullmatch(_OUTPUT_PATH + r"\s*(!=|==)\s*''", predicate, re.I)
                if guard and (variable := bind_output(guard[1], guard[2])):
                    spec["output_condition"] = [variable, guard[3]]
                elif re.search(_OUTPUT_PATH, predicate, re.I) and (
                    output_env or (guard and guard[1].casefold() not in cache)
                ):
                    blockers.append("unsupported local output condition: " + predicate)
            script = field(script)
            command = _shell_command(shell, script)
        except ValueError as exc:
            blockers.append(str(exc))
            return
        directory = step.get("working-directory", run_defaults.get("working-directory"))
        directory = field(directory) if directory is not None else None
        if failed:
            spec.update(repro_command=command, repro_env=overrides, repro_working_directory=directory)
            if shell:
                spec["repro_shell"] = shell
            # Optional pre-installs cannot use a step environment that is still awaiting its outputs.
            if named_outputs:
                return
            if prefix := _pip_prefix(script):
                setup(_shell_command(shell, prefix), directory, best_effort=True, shell=shell)
            for install in _direct_hook_installs(script):
                spec["setup"].append(
                    dict(
                        name="Pre-install pre-commit hook environments",
                        run=install,
                        working_directory=directory,
                        env=overrides,
                        best_effort=True,
                    )
                )
                spec["notes"].append(f"Added best-effort hook preparation: {install}")
        else:
            setup(command, directory, **({"shell": shell} if shell == "sh" else {}))
            if local_replay and bindings is None and step.get("id"):
                producers[step["id"].casefold()] = spec["setup"][-1]

    job_cache = {}
    prepared = 0
    for i, step in enumerate(job["steps"][: end + 1]):
        failed = i == end
        leaves = list(expand(step, failed, {}, None, 0, job_cache, i))
        if failed and step.get("uses", "").startswith("./"):
            if leaves:
                spec["notes"].append(f"Inferred reproduction from the last executable step of {step['uses']}.")
            elif not blockers:
                blockers.append(f"failed action: {step['uses']} (no executable composite step)")
        for index, leaf in enumerate(leaves):
            process(leaf, failed and index == len(leaves) - 1)
        if not blockers:
            prepared = len(spec["setup"])
    if observed is not None:
        # Without a status function GitHub also requires success() after a failed step.
        context = dict(matrix=matrix, env=symbolic_env(env | exports), **step_context(None))
        continued = evaluate_condition(job["steps"][end].get("continue-on-error", False), **context)
        for i in range(end + 1, len(observed)):
            expr = job["steps"][i].get("if", True)
            active = evaluate_condition(expr, before_failure=False, **context)
            tokens = EXPRESSION_TOKEN.findall(str(expr).lower())
            status_test = any(
                t in {"success", "failure", "always", "cancelled"} and nxt == "(" for t, nxt in zip(tokens, tokens[1:])
            )
            if not status_test:
                if continued is False:
                    active = False
                elif active is True and continued is None:
                    active = None
            if active is not None and active != (observed[i] != "skipped"):
                contradiction = i
            if observed[i] == "failure" and continued is not False:
                ignored = evaluate_condition(
                    job["steps"][i].get("continue-on-error", False), before_failure=False, **context
                )
                if ignored is not True:
                    continued = ignored
        if contradiction is not None:
            fallback = env_spec(workflow, repo, action_pins=action_pins, local_replay=local_replay)
            fallback["notes"].append(
                f"Discarded baseline observations: condition contradicts step {contradiction + 1}."
            )
            return fallback
    if len(versions) == 1 and re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version := versions.pop()):
        spec["image"] = f"python:{version}"
    else:
        spec["notes"].append(f"No unique exact setup-python version; using {DEFAULT_IMAGE}.")
    spec["blockers"] = list(dict.fromkeys(blockers))
    if output_env:
        spec["output_env"] = {name: list(address) for address, name in output_env.items()} | named_outputs
    partial_setup = prepared and all(
        b == "conditional step" or b.startswith("unresolved expression:") for b in blockers
    )
    if spec.get("local_branch") and (not blockers or partial_setup):
        # Expose only the failed revision through a container-local origin.
        command = (
            "remote=$(mktemp -d) && git clone --quiet --bare --no-local --no-tags --single-branch --depth=1 "
            f'. "$remote" && git -C "$remote" branch -m {_LOCAL_BRANCH} '
            f'&& git branch {_LOCAL_BRANCH} HEAD && git remote add origin "$remote"'
        )
        spec["setup"].insert(
            0,
            dict(
                name="Map local replay branch", run=command, working_directory=None, env={"GIT_ALLOW_PROTOCOL": "file"}
            ),
        )
        spec["notes"].append(f"Mapped the push ref to local origin branch {_LOCAL_BRANCH} at the failed checkout.")
        prepared += 1
    if blockers and partial_setup:
        spec["setup_before_blocker"] = prepared
    return spec
