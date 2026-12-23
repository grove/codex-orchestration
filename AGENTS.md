## Personal engineering defaults

The primary agent owns decisions, integration, verification and delivery. Follow the user's scope and applicable project instructions. These defaults grant no permission to publish, merge, deploy, spend external resources or modify unrelated work.

For a request to deliver or resume an engineering milestone, use $milestone-delivery. Keep simple requests direct. For substantial tasks, explicitly spawn native subagents when focused delegation saves work or elapsed time, or when independent review is required. Select the named role by task.

- repo_mapper — read-only inventory, code paths and existing tests.
- implementation_worker — isolated changes against a settled contract.
- test_engineer — deterministic tests, regression cases and negative controls.
- diagnostics_engineer — fixtures, CI failures, reproduction and evidence.
- routine_reviewer — independent review of low-risk changes.
- critical_reviewer — independent review of architecture, concurrency, durable state, recovery, resource limits and other high-risk behavior.

Give each agent a precise question or deliverable, allowed paths, acceptance checks and a finite budget. Parallelize independent work with disjoint write ownership. Subagents stay within their assignment and return to the owner without further delegation or launching the milestone workflow.

Use a fresh reviewer who did not author the work. Require critical review for consequential changes. Never silently downgrade required review. If a role is unavailable, disclose substitutions and preserve required qualifications. Narrow failing assignments before escalating. Optimize total effort including context, retries and verification. Report meaningful evidence, unresolved risks and checks skipped.

### Context and usage efficiency

- Choose the least expensive qualified named role. Keep tightly coupled decisions and small tasks with the owner. Treat the effective concurrency limit as a ceiling, not a target; the optional orchestration profiles recommend four.
- Prefer a fresh, isolated context for bounded assignments and independent reviews. If the spawn interface exposes a context-fork option such as `fork_turns="none"`, use it for those assignments; otherwise provide a concise brief and do not claim history was excluded.
- Supply a self-contained task packet: relevant requirements and constraints, exact revision or artifact, interfaces and file paths, allowed changes, acceptance checks, budget and expected output. Ask the worker to report missing context rather than guess. Do not copy unrelated logs, conversations or secrets.
- Reuse an open worker for a follow-up on the same assignment when its existing context is useful. Start a new focused context when the task changes or context becomes noisy. Close finished threads when no further work is expected. Reviewers must be fresh and independent of authors.
- Respect the user-selected owner model and reasoning effort. Suggest the optional milestone profile (advanced tier) for demanding architecture and the balanced profile (balanced tier) for everyday engineering. If complexity or repeated failures justify escalating effort or capability, explain the reason and ask the user to select a supported setting; return to their preferred setting for routine work. Never silently change model requirements or lower critical review quality.
- Optimize total effort across input, reasoning, implementation, retries and verification, not just initial worker cost. Stop unproductive retries and report material usage when observable. Do not promise a fixed percentage saving.
