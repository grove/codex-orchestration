# Codex orchestration

A risk-aware, usage-conscious configuration kit for personal Codex CLI settings. Keep architecture and integration with a strong owner, delegate bounded work to specialist models, and preserve independent review and milestone evidence.

## Defaults

| Agent | Model | Reasoning |
| --- | --- | --- |
| Owner | GPT-6.3 Astra | High |
| `repo_mapper` | GPT-6 Luna | High |
| `implementation_worker` | GPT-6 Luna | XHigh |
| `test_engineer` | GPT-6 Luna | High |
| `diagnostics_engineer` | GPT-6.1 Terra | High |
| `routine_reviewer` | GPT-6.1 Terra | High |
| `critical_reviewer` | GPT-6.3 Astra | High |

The configuration selects Standard speed (`service_tier = "default"`), enables native subagents, and caps open worker threads at four, excluding the owner. Four is a ceiling, not a target. No new default model or effort is imposed on unnamed agents.

The policy prefers focused, fresh contexts for bounded tasks and independent review, when isolation is available in the spawn interface. For a continuation on the same assignment, reuse the existing worker if its context remains valuable. `fork_turns="none"` is a conditional example of a spawn option, **not a global TOML setting** or a guaranteed capability of every client. Keep a self-contained brief and report unknown isolation when the option is unavailable.

For routine coordination use Astra High. If an unusually difficult decision justifies more effort, select Ultra temporarily in the model picker (if supported); return to High afterward. The kit does not dynamically switch the owner's model or effort. Cost and model availability depend on the account, client and workload.

## Install or upgrade

Requirements: a current Codex CLI on macOS or Linux and Python 3.11+ (standard library only).

Clone the repository, review its contents, and close Codex sessions that might write settings.

```sh
git clone https://github.com/grove/codex-orchestration.git
cd codex-orchestration
python3 install.py           # preview
python3 install.py --apply   # install after reviewing preview
```

The installer:

- Merges model, reasoning effort, service tier, agent enablement and concurrency into `$CODEX_HOME/config.toml` (default `~/.codex/config.toml`).
- Appends personal instructions to `AGENTS.md`, installs six roles in `agents/`, and installs the skill and checkpoint template in `~/.agents/skills/milestone-delivery` even with a custom `CODEX_HOME`.
- Preserves unrelated TOML values and existing unnamed-agent defaults, warning about the latter. On legacy configurations it updates `max_threads` in place; if both aliases exist it stops for manual reconciliation.
- Upgrades unmodified policy and skill files from the original milestone kit in place. Edited copies are left for manual reconciliation.
- Creates a private backup of changed files, with original contents and modes, before applying. Never share this backup: configuration may contain secrets.

There are no network downloads by the installer, sandbox-permission changes, plugins, or repository edits. Changed configuration and policy files are written with mode 0600. If a conflict, duplicate role, symlink, ambiguous TOML key or global override blocks installation, compare the shipped files and reconcile manually before retrying. Project settings, profiles, runtime overrides and managed policy may change effective settings.

## Verify once

Start a fresh session. Look for startup warnings. Use the model picker (or `/model`) and the skills picker (or `/skills`) to check that your selected models and milestone-delivery are available. `/debug-config`, where supported, helps inspect configuration precedence; start with `--strict-config` if supported to catch unknown keys.

A small, optional smoke test in a disposable repository (consumes usage):

> Ask repo_mapper to identify the test entry point and diagnostics_engineer to identify the CI configuration, both read-only. Request focused fresh contexts if supported. Then ask a fresh critical_reviewer to review one risk in the proposed local test plan. Report observable thread IDs, model, effort and context mode, marking unknowns explicitly. No edits or external actions.

Inspect the subagent UI or `/subagents` where available. Self-reported roles alone do not prove routing or history exclusion. Role instructions are behavioral guidance, not additional sandbox restrictions. If a required model or effort is unavailable, adapt the role configuration deliberately and disclose substitutions rather than silently downgrade a critical review.

To test the installer without using your personal settings, and optionally verify the installed CLI's effective config and skill discovery without making model requests:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/validate_cli.py
```

The CLI check requires a compatible local Codex executable. CI runs the Python-only tests on macOS and Linux, without credentials. See [validation and qualification](docs/validation.md) for the remaining authenticated checks and evidence template.

## Use

Invoke the skill for engineering milestones, not simple standalone requests. For example:

> $milestone-delivery Deliver MS-120 against the approved roadmap and qualification plan. Preserve the original checkout. Use the existing tracking issue for context. Stop at a reviewed local candidate. No remote writes.

Provide the actual scope, requirements, protected resources, acceptance criteria and authorized delivery boundary. Publishing, merging, deploying, spending external resources, and live experiments need explicit authorization. The kit does not grant any project-specific authority. Maintain a local milestone checkpoint and reconcile evidence with the exact candidate revision when resuming.

## Measure usage

Compare equivalent tasks with the same acceptance criteria, recording the owner and worker models/efforts, available usage metrics, context mode, time, retries, and verification results. Avoid concluding that a cheaper individual call is cheaper end to end if it produces rework. The kit contains no benchmark results or guarantee of subscription savings. Use the [paired benchmark protocol](docs/benchmark.md) for comparable runs.

## Restore

Use the exact private backup path printed during installation. Preview before applying:

```sh
python3 install.py --restore "/absolute/path/to/backup"
python3 install.py --restore "/absolute/path/to/backup" --apply
```

Restore checks installed contents first. If a file changed after installation, reconcile manually so later edits are not lost. Restore removes newly installed files and restores prior contents and modes. Empty directories and private backups remain. Use only your own trusted backup, then restart Codex.

## Versioning

See [CHANGELOG.md](CHANGELOG.md), [VERSION](VERSION), and the [release checklist](docs/releases.md). A versioned candidate is not an automatically published GitHub release.

## Official references

- [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Skills](https://learn.chatgpt.com/docs/build-skills)
- [Config basics](https://learn.chatgpt.com/docs/config-file/config-basic)
- [Configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)
- [Models](https://learn.chatgpt.com/docs/models)
- [Developer commands](https://learn.chatgpt.com/docs/developer-commands)
