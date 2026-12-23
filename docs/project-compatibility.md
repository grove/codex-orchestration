# Working with existing project operating models

The kit is a personal configuration layer. It does not require a project to
install the kit, copy its policies, change its specialist definitions, or adopt
its private evidence formats. It does not grant permissions or modify project
files. Use the project's authoritative instructions, roadmap, role definitions,
skills, risk classification, verification, and integration rules. The generic
milestone skill fills gaps; do not run a second milestone workflow when the
project already owns delivery, recovery, or reassessment.

## Start in a trusted project

- Install or upgrade the kit separately. Start a fresh session in the intended
  repository/worktree with `codex --profile milestone`, `codex --profile balanced`,
  or your usual settings. Trust the project only through your normal client and
  security process. Project settings and managed requirements can override
  personal profiles.
- Discover the project's instruction entry point, specialist roles, governing
  workflows and existing authoritative issue/PR evidence. Reconcile authorized
  work on resumption before changing overlapping files.
- Direct **every delegate** explicitly to that entry point, working directory,
  exact revision, owning contracts, required policy reading, bounded assignment,
  allowed paths, acceptance checks and budget. If full policies are required,
  summaries or a read receipt are insufficient. Do not assume automatic
  discovery or inherited context is current.
- Prefer qualified project-scoped specialists for their intended functions.
  The six personal roles remain available defaults for ordinary work or gaps.
  Preserve independent review, read-only boundaries, separate-context fallback,
  exact revision evidence and project-specific worktree/ownership rules.
- Treat four open workers as the recommended profile ceiling. Within the actual
  effective limit and authorized budget, adapt parallelism and worker choices to
  available test/review capacity, dependencies and total cost. Keep the
  user-selected owner setting; reusing an open delegate with still-current
  required context can save repeated policy loading. Start initial independent
  reviews fresh and recheck changes as the project requires.

## Project specialist model selection

Codex can load personal roles under `$CODEX_HOME/agents/` and project roles
under a trusted project's `.codex/agents/`. The kit registry renders only
kit-owned templates. It never rewrites a project role, silently pins its model,
or changes global defaults for unspecified workers. If a personal role and a
project role share a name, inspect which definition the client actually uses;
do not claim the kit role's model was selected from its name alone. The optional
routing extension compares additional distinct role names only.

A project role can set its own model and effort. Those explicit role-file
settings take precedence over spawn/default selections for the corresponding
fields. Where a role leaves fields unset, use authorized explicit spawn
selection if the interface supports it; otherwise effective agent defaults
or the parent's model/effort may apply. See the official
[custom agent instructions](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)
for resolution details in the installed client. A generic kit reviewer named
in the task is not automatically an equivalent project specialist. If the
required capability is unavailable, disclose the gap, use the project's
qualified independent fallback where possible, and hold only the affected
integration if the required evidence remains unavailable.

As an illustrative mapping, [Rockstream2](https://github.com/trickle-labs/rockstream2)
defines `rockstream_architect` for independent architecture reassessment and
`rockstream_verifier` for adversarial verification. Use those roles when its
[operating model](https://github.com/trickle-labs/rockstream2/blob/main/docs/design/agent-development.md)
calls for them; a reasonable initial selection for demanding work is the
registry's advanced model at high effort (subject to support and approval).
Use personal workers for bounded execution when appropriate. Do not hard-code
model identifiers into the project or replace its independent verification
and milestone acceptance procedures. Read the project's required foundational
policies in full when directed. Reuse its resumption and reassessment skills,
rather than introducing a second checkpoint or governance process.

## Qualification and evidence

In a disposable worktree, first verify that project's expected skills and
roles are available alongside the kit and that applicable permission and
config layers are unchanged. Ask a fresh project specialist a bounded read-only
question against a pinned revision, with explicit policy context and scope.
Inspect client metadata for real role, model, effort and context mode, and
verify that the returned evidence actually addresses the project contract.
Do not infer routing, policy reading or independence from self-reporting.
The offline CLI test exercises skill coexistence and profile parsing using a
synthetic project; actual model routing and full worker policy loading require
an authenticated, authorized exercise.

Reuse the project's existing issue and PR records, scoped CI, review findings,
resource measurements and actual integration identity. Personal evidence and
benchmark tools are optional, private checks of supplied observations. They do
not establish the project's risk classification, reviewer qualifications,
required checks or acceptance and must not become an extra gate. If useful,
[extend the offline checker](evidence.md#optional-project-evidence) with
explicit candidate-scoped requirements and project-role routing expectations.
Do not publish private transcripts or credentials.
