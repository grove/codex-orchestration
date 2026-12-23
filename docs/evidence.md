# Private evidence records

Keep these records outside the repository. All examples use synthetic data.
Replace every value with an actual observation or `"unknown"`. Reference sanitized
logs by local identifier. The checker returns zero only for consistent records.
It cannot authenticate observations, prove independence, discover omitted
requirements or grant approval.

## Milestone handoff

Run `python3 scripts/verify_evidence.py milestone /path/to/handoff.json`.
List every required check, including skipped or failed checks. Use stable,
case-sensitive identities for authors and reviewers. A fresh reviewer must
be a non-author. A `routine` milestone allows either reviewer role.
A `high` risk milestone requires critical review. Revalidate affected checks and review
for a changed candidate under project rules. A fresh reviewer may perform follow-up
rechecks where those rules allow. Unresolved risks block a clean result.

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

## Optional project evidence

Use the existing issue, PR and review evidence as the authoritative record.
The following is an optional private consistency check for projects with their
own specialist names or applicability decisions. No project needs a new
configuration file, registry, evidence format or approval step to use the kit.

To check an exported milestone record, supply a separate candidate-scoped
requirements snapshot derived from the project's existing contract, risk
classification and review/check rules. Do not derive requirements from the
observations being validated or invent a weaker requirement to obtain a pass.

```sh
python3 scripts/verify_evidence.py milestone /private/handoff.json --project-policy /private/requirements.json
```

Example requirements snapshot (synthetic):

```json
{
  "candidate": "abc123",
  "risk": "high",
  "review_roles": {"rockstream_verifier": "high"},
  "checks": {
    "installer tests": "required",
    "connector compatibility": "may_be_inapplicable"
  }
}
```

The candidate and risk must match the handoff. Only the declared project roles
can satisfy review; `high` is a qualifying critical reviewer and `routine`
can clear routine risk only. The checker cannot determine actual qualifications
from a name. Built-in reviewer qualifications cannot be redefined.

List every declared check in the handoff. A required check must pass. A check
explicitly marked `may_be_inapplicable` can pass or carry `status:
"not_applicable"` with the exact candidate, nonempty `rationale` explaining
why the contract does not require it, and an `evidence` reference to that
disposition. Failed, skipped, stale, missing or unknown evidence is still
incomplete; at least one applicable check must pass. An example added check
in the handoff:

```json
{
  "candidate": "abc123",
  "status": "not_applicable",
  "rationale": "The approved change is confined to documentation",
  "evidence": "reviewed scope, PR 17"
}
```

Replace the handoff's review role with the actual qualified reviewer and
retain independent, fresh initial review and exact-candidate evidence.
An optional `limitations` list of objects with `scope`, `reason` and
`evidence` can record qualified limitations outside current acceptance.
Every unresolved in-scope risk still belongs in `unresolved_risks` and blocks
a clean result. A consistent record does not establish integration, maintainer
acceptance, successor authorization, qualification or release.

For routing, optionally request additional project-role expectations from
an explicitly approved mapping:

```sh
python3 scripts/verify_evidence.py routing /private/observations.json --project-roles /private/project-roles.json
```

```json
{
  "rockstream_architect": {"model": "gpt-6.3-astra", "effort": "high"},
  "rockstream_verifier": {"model": "gpt-6.3-astra", "effort": "high"}
}
```

Supply observed metadata for both profiles, all six kit roles and these
additional roles, using the same `model`, `effort`, `isolated` and
`evidence` fields as other roles. The optional expectations cannot redefine
a kit role or profile. They compare only explicit observations against
explicit expectations and never configure, authenticate or invoke a model.
If runtime observations or fresh isolation are unavailable, report unknown
and follow the project's independent-review fallback. The offline checker
cannot establish live routing from role descriptions.
