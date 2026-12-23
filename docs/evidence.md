# Private evidence records

Keep these records outside the repository. Both examples use synthetic data.
Replace every value with an actual observation or `"unknown"`. Reference sanitized
logs by local identifier. The checker returns zero only for consistent records.
It cannot authenticate observations, prove independence, discover omitted
requirements or grant approval.

## Milestone handoff

Run `python3 scripts/verify_evidence.py milestone /path/to/handoff.json`.
List every required check, including skipped or failed checks. Use stable,
case-sensitive identities for authors and reviewers. A fresh reviewer must
be a non-author. A `routine` milestone allows either reviewer role.
A `high` risk milestone requires critical review. Repeat checks and review
for a changed candidate. Unresolved risks block a clean result.

```json
{
  "candidate": "abc123",
  "authors": ["worker-1", "owner"],
  "risk": "high",
  "checks": {
    "installer tests": {"candidate": "abc123", "status": "pass", "evidence": "run-17"}
  },
  "review": {
    "candidate": "abc123", "role": "critical_reviewer", "reviewer": "review-2",
    "fresh": true, "status": "clear", "evidence": "review-notes-2"
  },
  "unresolved_risks": []
}
```

## Routing qualification

Follow the [authenticated checks](validation.md) first. Use runtime model and
effort metadata, effective profile limits, observed service tier and the
client's context mode for a fresh isolated assignment per role. Leave missing
values unknown even when the configured values are known. Self-reported agent
names or a lack of recall cannot establish routing or isolation.

Run `python3 scripts/verify_evidence.py routing /path/to/observations.json`.
Add `--registry /path/to/approved.toml` to compare against a custom mapping.
This checks both optional profiles and all six roles. The normal owner
depends on personal settings and should be checked separately.

```json
{
  "balanced": {"model":"gpt-6.2-sol","effort":"high","worker_cap":4,"service_tier":"default","evidence":"session-1"},
  "milestone": {"model":"gpt-6.3-astra","effort":"high","worker_cap":4,"service_tier":"default","evidence":"session-2"},
  "repo_mapper": {"model":"gpt-6-luna","effort":"high","isolated":true,"evidence":"thread-1"},
  "implementation_worker": {"model":"gpt-6-luna","effort":"xhigh","isolated":true,"evidence":"thread-2"},
  "test_engineer": {"model":"gpt-6-luna","effort":"high","isolated":true,"evidence":"thread-3"},
  "diagnostics_engineer": {"model":"gpt-6.1-terra","effort":"high","isolated":true,"evidence":"thread-4"},
  "routine_reviewer": {"model":"gpt-6.1-terra","effort":"high","isolated":true,"evidence":"thread-5"},
  "critical_reviewer": {"model":"gpt-6.3-astra","effort":"high","isolated":true,"evidence":"thread-6"}
}
```
