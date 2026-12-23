# Validation and qualification

The kit is configuration plus guidance. Offline verification establishes that files install and that a specific client accepts the effective configuration; it cannot prove which model actually runs a request, what context reaches a worker, or how much allowance a task uses.

## Offline checks (no account or model usage needed)

From this checkout, with Python 3.11+:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/validate_cli.py
```

The latter requires Git and a compatible preinstalled Codex CLI providing strict startup validation and the public app-server config/skill read RPCs. It creates a clean, temporary home and project, passes a minimal environment rather than forwarding your credentials, installs into that home, checks preservation of a sample global config, strict-parser rejection of a deliberately unknown key, profile selection (including malformed-profile negative controls), profile values when loaded as standalone temporary configs, explicit opt-in global defaults, and coexistence of enabled personal and project skills with a trusted synthetic project configuration layer, including a conflicting project worker limit overriding the user limit. It checks unchanged fixture role, skill, policy and configuration files; role discovery and worker policy loading are not verified offline. Actual layered session metadata still requires manual verification. It never starts a model turn or invokes the configured agents. Failure on an older client is a compatibility gap, not permission to change your normal config.

CI runs the Python-only checks on macOS and Linux for Python 3.11, 3.12 and 3.13. It does not install Codex, use credentials, invoke model turns or verify account-specific features.

## Candidate validation record (0.4.0)

On 2026-12-23, Linux Python 3.12.16 and 3.13.5 each passed all 20 installer tests and the offline CLI validator (Codex 0.172.0-alpha.2). Synthetic catalog tests exercised compatibility, missing/unsupported models and efforts, pagination, explicit migration approval, migration from exact v0.3.0 bytes, conflict refusal, state validation and rollback. The default registry rendered all nine legacy native files byte-for-byte; Python/TOML syntax, workflow YAML and personal-path checks passed. No authenticated catalog or live model routing was verified. Consult Actions for the exact candidate CI run.

## Previous candidate validation record (0.3.0)

On 2026-12-23, in a Linux test environment:

- Installer regression suite: 14/14 passed on Python 3.12.16 and 3.13.5.
- Offline CLI validator: passed on Codex 0.172.0-alpha.2 with both Python versions, including global preservation, strict startup, both profile-selection negative controls, standalone profile values, skill discovery and explicit opt-in.
- Python syntax, TOML, profile equivalence, workflow YAML, and personal-path checks passed.
- Authenticated model routing, layered session metadata and empirical usage remain unverified; see Actions for the candidate's CI results.

## Previous candidate validation record (0.2.0)

On 2026-12-23, in a Linux test environment:

| Check | Result |
| --- | --- |
| Installer tests (Python 3.12.16) | 10 passed |
| Installer tests (Python 3.13.5) | 10 passed |
| CLI offline validator (Codex 0.172.0-alpha.2, Python 3.12 and 3.13) | Passed on both: strict startup, unknown-key negative control, effective config, enabled skill |
| Python syntax, role TOML, workflow YAML | Parsed successfully |
| Authenticated tests and benchmark | Not run; isolated CLI was not logged in |
| GitHub Actions matrix | See Actions for the candidate commit; local checks do not establish CI results |

These observations describe the tested environment, not all Codex versions or account entitlements.

## Authenticated qualification (manual, bounded)

Run on your own authenticated CLI after reviewing the installer preview. Keep all model calls within your account, repositories and authorized tasks. Never copy authentication files or raw sensitive transcripts into shared evidence.

1. Start a fresh session using `codex --profile milestone` for the expected values in the table; repeat with `codex --profile balanced` (Sol High), and with no profile (your unchanged preferences). Check the model and effort in the picker, and inspect effective config with `/debug-config` where available. Record CLI version, kit revision, account/workspace model availability and effective settings. Distinguish configured values from provider-observed request metadata.
2. In a small disposable repository containing only a toy local project, run the read-only smoke test in the README. Expand it to each named role, one at a time if necessary; confirm the worker name, actual model and reasoning effort from available runtime metadata. If routing metadata is missing, record unknown rather than relying on a worker's self-report.
3. To assess context exclusion, compare a fresh focused assignment with a continuation on a toy task. Use a short, non-sensitive unrelated marker in the parent conversation; omit it from the fresh brief. If supported, inspect the actual context mode/metadata. Do not treat a model's ability or inability to recall a marker as definitive proof of isolation.
4. Verify the effective speed and, if exposed, actual request tier from the client or provider metadata. Check that the worker count never exceeds the configured ceiling. Keep this exercise small; no need to deliberately exhaust concurrency or allowance.
5. For a project with its own specialists and workflows, perform the additional [project qualification](project-compatibility.md#qualification-and-evidence) and record observed role selection, model, effort and context for its specialists.
6. Record what was observed, what was inferred, and what remains unverified. Stop if the model or effort is unavailable; do not silently substitute a weaker required reviewer. Never claim a successful runtime check based solely on offline TOML parsing.

| Check | Expected | Observed | Status/evidence |
| --- | --- | --- | --- |
| Owner | Astra High | | |
| Service tier | Standard (`default`) | | |
| Open worker cap | 4 | | |
| Repo mapper | Luna High | | |
| Implementation worker | Luna XHigh | | |
| Test engineer | Luna High | | |
| Diagnostics engineer | Terra High | | |
| Routine reviewer | Terra High | | |
| Critical reviewer | Astra High | | |
| Context isolation | supported and observable, or explicit unknown | | |
| Skill discovery | enabled | | |

Use `pass`, `fail`, `unknown` or `not run`. Leave this template blank in source control; store any actual user-specific evidence outside this public repository.

References: [Codex configuration](https://learn.chatgpt.com/docs/config-file/config-reference), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [app-server API](https://learn.chatgpt.com/docs/app-server), [developer settings](https://learn.chatgpt.com/docs/developer-settings).
