---
name: milestone-delivery
description: Deliver or resume a software engineering milestone across specification, implementation, independent review, verification and authorized integration. Use for end-to-end milestone goals. Skip standalone questions, planning-only requests and individual delegated assignments.
---

# Milestone delivery

The primary agent coordinates this workflow. Use the project's terminology and binding requirements. Scale the work to the actual risk. Continue through every authorized stage without pausing for routine handoffs.

## Establish the starting point

1. Read governing instructions, roadmap, requirements, design decisions and qualification plan. Identify the requested outcome, exclusions, protected resources, authorized actions and decisions reserved to maintainers.
2. Verify current branch, base revision, local changes, existing work, tracking issues and prior evidence. Reconcile drift from supplied revisions. Preserve user changes. Respect untouched checkouts and use an isolated worktree when required or useful.
3. Reuse existing tracking. Create or update external records only when authorized. Otherwise keep a local checkpoint. Map each acceptance criterion to an observable result, verification method and evidence location. Identify dependencies and unresolved decisions.
4. On resume, reconcile the last checkpoint with actual files, revisions, reviews and CI. Reuse still-valid evidence. Reopen affected checks after changes.

## Specify and divide the work

Keep architectural decisions and integration with the owner. Use repo_mapper for bounded inventories. Select the smallest coherent design. Specify invariants, failure behavior, compatibility, resource bounds, rollout and recovery where relevant. Resolve conflicting requirements explicitly. For high-risk changes obtain fresh critical_reviewer feedback on the specification before implementing sensitive transitions.

Spawn only useful roles. Give each the relevant contract, base or candidate, output, allowed paths, exclusions, checks and a finite time or attempt budget. Use implementation_worker for settled components, test_engineer for independent test construction and diagnostics_engineer for tooling and evidence. Avoid concurrent writes to the same files or shared fixtures. Prefer isolated contexts for self-contained assignments when the spawn interface supports them (for example, `fork_turns="none"`); otherwise keep the brief focused and note unknown isolation. Supply all binding constraints, the exact revision, relevant references and expected output, without unrelated history or sensitive data. Reuse a worker only for a continuation within the same assignment; close finished threads. Handle tightly coupled decisions directly. If a worker stalls, narrow the question or take it back. Escalate effort or capability when justified by evidence and risk, without weakening required reviews. Record significant retries, context choices and substitutions.

## Implement and verify

Work in small reviewable increments. Inspect each returned change. Run focused deterministic checks before expensive suites. Include boundary, negative and regression cases. Check that tests distinguish the intended behavior from plausible defects. For stateful systems verify crash, restart, concurrency, cleanup and subsequent operation as applicable.

Before live experiments confirm authorization, isolation, exclusive ownership, hypothesis, acceptance thresholds, pinned inputs, finite runtime and resource limits, stop conditions and cleanup. Obtain applicable independent safety and methodology review. Respect project limits. Preserve sanitized diagnostics on failure, verify cleanup and retry only after addressing the cause or refining the hypothesis.

## Review and integrate

Give a fresh routine_reviewer or critical_reviewer the contract, base, exact candidate and evidence. For high-risk work require critical_reviewer. Use a fresh independent thread and exclude authors. Where the spawn interface supports isolation, exclude inherited conversation history and pass the binding contract, scope, revision and evidence explicitly. If isolation is unavailable, disclose the limitation; do not claim it was enforced. Resolve substantive findings. Recheck affected review and verification when base, candidate or methodology changes. Record unresolved gaps honestly. A subagent assessment cannot satisfy a required external approval by itself.

Follow repository protections. Only publish or merge within granted authority after required checks and approvals. If authorized to merge, identify the resulting commit and verify required post-merge checks against that exact revision. Distinguish pre-merge experiments from post-merge results. Diagnose failures and repeat affected steps within scope. Keep release and formal acceptance separate unless expressly authorized.

## Checkpoint and finish

At meaningful transitions or before interruption, update one concise record using checkpoint.md in this skill directory. Keep sensitive data out. If blocked, complete independent safe work and state the smallest missing input or permission. Never claim a blocked criterion passed.

Finish at the authorized delivery boundary. Report revisions, links where available, acceptance evidence, review disposition, failed or skipped checks, residual risks, delegation and measurable usage. Mark unknown costs as unknown. Recommend acceptance only when supported by the governing criteria.
