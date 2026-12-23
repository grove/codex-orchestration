# Paired usage benchmark

Compare delegation strategies using equivalent work. No account measurements are included.

| Config ID | Assignment |
| --- | --- |
| `owner` | Owner alone, the baseline |
| `worker` | Owner and implementation worker |
| `review` | Owner, implementation worker and independent reviewer |
| `milestone` | Full milestone workflow, including verification and review |

Choose disposable tasks where every compared strategy is permitted. Keep required review in place on actual engineering work.

## Protocol

- Pick several small, ordinary engineering tasks in a disposable local test repository: a bounded feature, a regression test, a routine review and a diagnostic investigation. Use the same revision, task prompt, acceptance checks and delivery boundary for each comparison.
- Run each configuration in a fresh session and clean worktree, with the same account, model availability, client version and service tier where comparable. Hold the owner model and effort constant. Record all manual overrides and context modes. Alternate the run order across task pairs to reduce order and cache bias.
- Predefine a finite time and usage budget for each run. Use only normal account-supported tools. Record retries, incomplete or failed tasks, and all skipped checks rather than discarding inconvenient outcomes.
- Verify the result independently against the same acceptance checks. Usage reductions are only meaningful if comparable quality and delivery criteria pass.
- Record the observable usage metric and unit, separately from elapsed time and tokens. Account allowance percentages can be coarse, refresh on different windows and include other work; mark a contaminated or unobservable measurement unknown. Do not convert API pricing directly into subscription consumption.
- Repeat each comparison when the budget allows. Report all pairs, median results and the number of qualifying pairs. Do not combine incompatible usage units, windows, or incomplete results.

## Blank run record

Store records in a private workspace, not in this public repository. Use one row per run.

| Pair | Config/version | Task/revision | Owner/model/effort | Worker roles/models | Tier/context mode | Time (s) | Usage value/unit/window | Retries | Checks passed/total | Result | Evidence/gaps |
| --- | --- | --- | --- | --- | --- | ---: | --- | ---: | --- | --- | --- |
| | owner | | | | | | | | | | |
| | worker | | | | | | | | | | |

For each pair with identical usage units, equivalent passing outcomes, and a positive baseline:

- Usage reduction (%) = 100 × (baseline usage − revised usage) / baseline usage.
- Time reduction (%) = 100 × (baseline time − revised time) / baseline time, if baseline time is positive.

Do not compute a percentage for unknown/zero baselines or compare unlike units. Report any quality regression alongside usage and time. A negative percentage means the revised configuration consumed more or took longer. Keep failed or unqualified pairs visible as separate outcomes, not as savings.

## Offline report

Run `python3 scripts/benchmark.py /private/runs.json` to print JSON. The script never invokes Codex. Use a new file for each account, client, owner setting and kit version. Record a JSON array with one object per run, using the following blank example as a starting point.

```json
[
  {"pair":"fix-1","task":"fix","revision":"commit","checks":"suite-v1","config":"owner","result":"incomplete","retries":0,"seconds":null,"usage":null,"unit":"tokens","window":"run"},
  {"pair":"fix-1","task":"fix","revision":"commit","checks":"suite-v1","config":"worker","result":"incomplete","retries":0,"seconds":null,"usage":null,"unit":"tokens","window":"run"}
]
```

Give each repetition a distinct `pair` ID. Include one owner and up to one run per other configuration per ID. Use stable identifiers for the exact task prompt, revision and acceptance suite. Mark `result` as `pass` only after equivalent independent verification, otherwise use `fail` or `incomplete`. Include all retries in the elapsed seconds and usage totals. Use null for unavailable or contaminated measurements.

The report retains excluded comparisons and groups qualifying medians by config, unit and window. A missing or zero baseline time excludes only the time metric. The tool compares labels and recorded outcomes. Confirm the underlying evidence separately before publishing aggregate results or changing effort presets.
