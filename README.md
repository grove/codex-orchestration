# Codex orchestration

A risk-aware, usage-conscious configuration kit for personal Codex CLI settings. Keep architecture and integration with a strong owner, delegate bounded work to specialist models, and preserve independent review and milestone evidence.

## Defaults

| Agent | Model | Reasoning |
| --- | --- | --- |
| Owner | User-selected (see profiles below) | User-selected |
| `repo_mapper` | GPT-6 Luna | High |
| `implementation_worker` | GPT-6 Luna | XHigh |
| `test_engineer` | GPT-6 Luna | High |
| `diagnostics_engineer` | GPT-6.1 Terra | High |
| `routine_reviewer` | GPT-6.1 Terra | High |
| `critical_reviewer` | GPT-6.3 Astra | High |

The installer leaves global `config.toml` unchanged by default, including missing values. The named roles retain their capability tier and effort requirements. The installer renders concrete model IDs from `models.toml`. The files in `agents/`, `profiles/`, and the root `config.toml` are source templates, not native Codex configuration; do not copy them directly. No new default model or effort is imposed on unnamed agents.

## Configuration profiles

| Session | Owner | Speed | Open worker limit |
| --- | --- | --- | --- |
| Normal Codex session | Your existing preference | Your existing preference | Your existing preference |
| `codex --profile balanced` | GPT-6.2 Sol High | Standard | 4 |
| `codex --profile milestone` | GPT-6.3 Astra High | Standard | 4 |

Both profiles enable native subagents. Four is the recommended initial ceiling for these profiles; choose actual parallelism within effective client limits and project requirements. Profile files are installed as `$CODEX_HOME/balanced.config.toml` and `$CODEX_HOME/milestone.config.toml`. They layer over the global config when explicitly selected; project and managed overrides can still affect the effective settings. Existing nonidentical profile files are conflicts by default. Explicit model migrations can update only exact, previously kit-managed files.

A normal session continues to use your configured model and settings. If the file is absent, Codex uses its own defaults; installation does not create it. If agents are explicitly disabled globally, the installer warns and leaves the setting unchanged. Selecting an orchestration profile enables them for that profile, subject to policy.

The policy prefers focused, fresh contexts for bounded tasks and independent review, when isolation is available in the spawn interface. For a continuation on the same assignment, reuse the existing worker if its context remains valuable. `fork_turns="none"` is a conditional example of a spawn option, **not a global TOML setting** or a guaranteed capability of every client. Keep a self-contained brief and report unknown isolation when the option is unavailable.

For routine coordination use your chosen model. Consider the balanced profile for everyday engineering or milestone for more demanding architecture. If an unusually difficult decision justifies more effort, select a supported higher effort temporarily, then return to your preferred setting. The kit does not dynamically switch the owner's model or effort. Cost and model availability depend on the account, client and workload.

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

- Preserves the entire global `$CODEX_HOME/config.toml` byte-for-byte, including unset preferences and file mode. Installs the two optional session profiles separately.
- Appends personal instructions to `AGENTS.md`, installs six roles in `agents/`, and installs the skill and checkpoint template in `~/.agents/skills/milestone-delivery` even with a custom `CODEX_HOME`.
- Preserves existing unnamed-agent defaults and unrelated TOML values. Warns about unnamed-agent defaults or disabled agents. If both concurrency aliases exist, it stops for manual reconciliation.
- Upgrades recognized unmodified policy and skill files from the original kit, the 0.2.0/0.3.0 policy and the merged 0.4.0 baseline in place. Edited copies are left for manual reconciliation.
- Creates a private backup of changed files, with original contents and modes, before applying. Never share this backup: configuration may contain secrets.

There are no network downloads by the installer, sandbox-permission changes, plugins, or repository edits. Changed configuration and policy files are written with mode 0600. If a conflict, duplicate role, symlink, ambiguous TOML key or global override blocks installation, compare the shipped files and reconcile manually before retrying. Project settings, profiles, runtime overrides and managed policy may change effective settings.

### Explicitly adopt global defaults (optional)

Use this only if you want to change your personal global owner to Astra High, service tier to Standard, agents enabled and worker cap to four:

```sh
python3 install.py --overwrite-defaults          # preview
python3 install.py --apply --overwrite-defaults  # apply
```

Only those five global fields are changed; the installer preserves other TOML values. On legacy configs the concurrency alias `max_threads` is updated in place. Profile conflicts still stop installation, even with this flag. Upgrading from an earlier installer does not reconstruct or automatically revert previously overwritten settings; restore an appropriate trusted backup before upgrading if needed, or edit the global config deliberately.

## Model changes and compatibility

The central [model registry](models.toml) maps capability tiers to explicit model IDs and allowed efforts. The installer renders native files without tier placeholders; the workflows keep stable role names.

Keep a private proposed registry and provide a complete, sanitized account-scoped model catalog (see [model migration](docs/model-migration.md)). No model is selected automatically, and a catalog result is evidence about that supplied snapshot, not proof of live access.

```sh
python3 install.py --check-models --catalog /path/to/catalog.json --registry /path/to/proposed-models.toml
python3 install.py --update-models --catalog /path/to/catalog.json --registry /path/to/proposed-models.toml
python3 install.py --update-models --apply --catalog /path/to/catalog.json --registry /path/to/proposed-models.toml
```

Review the preview before applying. Preserve the approved registry for subsequent installs. Migration requires all six roles and both profiles to be present and recognized. Run a normal install separately for missing files, policy or skill upgrades. The migration flag changes only model and effort fields in unmodified previously managed files, never global preferences. The private `orchestration-managed.json` record and all changed native files are backed up together; edited files block migration and require manual reconciliation. A clean first install of the shipped registry remains offline.

## Use with existing project workflows

Prefer the project's own specialist roles and milestone, resumption, reassessment,
review and evidence procedures. The personal roles and generic milestone skill
fill remaining gaps; no project changes or additional governance are required.
See [project compatibility](docs/project-compatibility.md) for role selection,
explicit delegate policy context, adaptive allocation and a qualification example.

## Verify once

Start a fresh session with the desired profile, e.g. `codex --profile milestone`. Look for startup warnings. Use the model picker (or `/model`) and the skills picker (or `/skills`) to check that your selected models and milestone-delivery are available. `/debug-config`, where supported, helps inspect configuration precedence; start with `--strict-config` if supported to catch unknown keys.

A small, optional smoke test in a disposable repository (consumes usage):

> Ask repo_mapper to identify the test entry point and diagnostics_engineer to identify the CI configuration, both read-only. Request focused fresh contexts if supported. Then ask a fresh critical_reviewer to review one risk in the proposed local test plan. Report observable thread IDs, model, effort and context mode, marking unknowns explicitly. No edits or external actions.

Inspect the subagent UI or `/subagents` where available. Self-reported roles alone do not prove routing or history exclusion. Role instructions are behavioral guidance, not additional sandbox restrictions. If a required model or effort is unavailable, adapt the role configuration deliberately and disclose substitutions rather than silently downgrade a critical review.

To test the installer without using your personal settings, and optionally verify the installed CLI's effective config and skill discovery without making model requests:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/validate_cli.py
```

The CLI check requires a compatible local Codex executable. CI runs the Python-only tests on macOS and Linux, without credentials. See [validation and qualification](docs/validation.md) for the remaining authenticated checks and evidence template.

## Evidence and usage

- [Check a private milestone handoff or runtime routing observations](docs/evidence.md) against the candidate revision, review requirements or approved registry.
- [Compare paired usage records](docs/benchmark.md) across owner-only, worker, review and full milestone runs. Failed and incomparable pairs remain visible.

These tools run offline and check supplied records. Collect runtime evidence separately before drawing conclusions about routing, isolation or savings.

## Use

Select the milestone profile when desired and follow the project workflow; invoke the generic skill to fill gaps for engineering milestones, not simple standalone requests. For example:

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

Restore checks contents and modes before writing. After an interrupted install or restore, rerun restore against the same backup. Files already in their original state are skipped, including new files that are still absent. If a file changed after installation, reconcile manually so later edits are not lost. Restore removes newly installed files and restores prior contents and modes. Empty directories and private backups remain. Use only your own trusted backup, then restart Codex.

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
