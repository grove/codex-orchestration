# Paired usage benchmark

Measure the original kit versus the revised kit using comparable work, not isolated API prices or anecdotes. No benchmark results are supplied.

## Protocol

- Pick several small, ordinary engineering tasks in a disposable local test repository: a bounded feature, a regression test, a routine review and a diagnostic investigation. Use the same revision, task prompt, acceptance checks and delivery boundary for each comparison.
- Run each configuration in a fresh session and clean worktree, with the same account, model availability, client version and service tier where comparable. Compare the original settings as shipped with the revised settings as shipped; record all manual overrides and context modes. Alternate the run order across task pairs to reduce order and cache bias.
- Predefine a finite time and usage budget for each run. Use only normal account-supported tools. Record retries, incomplete or failed tasks, and all skipped checks rather than discarding inconvenient outcomes.
- Verify the result independently against the same acceptance checks. Usage reductions are only meaningful if comparable quality and delivery criteria pass.
- Record the observable usage metric and unit, separately from elapsed time and tokens. Account allowance percentages can be coarse, refresh on different windows and include other work; mark a contaminated or unobservable measurement unknown. Do not convert API pricing directly into subscription consumption.
- Repeat each comparison when the budget allows. Report all pairs, median results and the number of qualifying pairs. Do not combine incompatible usage units, windows, or incomplete results.

## Blank run record

Store records in a private workspace, not in this public repository. Use one row per run.

| Pair | Config/version | Task/revision | Owner/model/effort | Worker roles/models | Tier/context mode | Time (s) | Usage value/unit/window | Retries | Checks passed/total | Result | Evidence/gaps |
| --- | --- | --- | --- | --- | --- | ---: | --- | ---: | --- | --- | --- |
| | original | | | | | | | | | | |
| | revised | | | | | | | | | | |

For each pair with identical usage units, equivalent passing outcomes, and a positive baseline:

- Usage reduction (%) = 100 × (baseline usage − revised usage) / baseline usage.
- Time reduction (%) = 100 × (baseline time − revised time) / baseline time, if baseline time is positive.

Do not compute a percentage for unknown/zero baselines or compare unlike units. Report any quality regression alongside usage and time. A negative percentage means the revised configuration consumed more or took longer. Keep failed or unqualified pairs visible as separate outcomes, not as savings.

There is no automatic benchmark runner; the protocol leaves model usage and engineering actions under your control.
