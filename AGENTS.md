# Repository rules

- Write all source comments and docstrings in English.
- Treat prompts, tool and API schemas, user-facing strings, configuration keys and output formats as runtime content: do not reword them as part of refactoring, and keep them byte-identical unless a change is the explicit goal.
- Experiment results must come from the committed code: do not change behaviour without updating the documented experiment protocol.
- Run `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest` before proposing a change.
- Design documents (`SRS.md`, `decisions.md`, `Research/`) are written in Chinese; keep code and comments in English.
