# Model lifecycle and migration

The four stable capability tiers are economy, balanced, diagnostics, and advanced. Role and profile templates refer to them with `model_tier`; the installer replaces the tier with a concrete `model` and native reasoning effort. `models.toml` is the source of model IDs. Do not copy source templates into Codex directly.

## Prepare a proposal

1. Check the authenticated Codex model picker and the official [model catalog interface](https://learn.chatgpt.com/docs/app-server#list-models-modellist) for the account/workspace/provider you intend to use. Compare capability, cost and measured task quality; don't infer equivalence from a version number.
2. Supply a complete JSON model/list result, or the same sanitized shape assembled from verified account metadata. Do not include credentials, raw personal transcripts or private account data. If paginated, collect all pages into one data array and set nextCursor to null. A partial response must not be treated as a complete catalog.
3. Copy models.toml to a private proposed registry. Edit only the intended tier's explicit model ID and allowable efforts. For a model that cannot use an existing role's effort, record an explicit per-template choice in an optional table:
 
```toml
[effort_overrides]
"agents/implementation_worker.toml" = "high"
```

This is an example of an explicit choice, not a recommendation to downgrade. The catalog must advertise the chosen model/effort pairs, including those used by the opt-in global defaults. Do not weaken critical review quality. The checker reports absent models, missing/unadvertised effort, and notices for hidden models or successor metadata. Absence is not proof of deprecation; a supplied snapshot can be stale. The tool does not contact a provider, discover replacements or authenticate.

## Check, preview, approve and apply

```sh
python3 install.py --check-models --registry /path/to/proposed.toml --catalog /path/to/catalog.json
python3 install.py --update-models --registry /path/to/proposed.toml --catalog /path/to/catalog.json
python3 install.py --update-models --apply --registry /path/to/proposed.toml --catalog /path/to/catalog.json
```

The first command is read only. The second previews exact model/effort changes and paths. The third is explicit approval of that proposal; do not change the inputs in between. Keep the approved registry and catalog privately and reuse them on later installs. The shipped default registry is not rewritten. Ordinary reinstallation with a different mapping fails if it would change existing managed files.

The local managed-file record stores hashes for the six roles and two profiles. Migration requires all eight files. It skips global settings, personal policy and milestone skill installation. Run a normal install separately to upgrade those files. Previously installed files can migrate only when unchanged against their recorded hashes or exact version 0.3.0 fixture bytes (where no record exists), and old/new native configuration differences are restricted to model and effort. A modified file or non-model change blocks the entire install before any writes. Reconcile it manually: the installer deliberately does not merge arbitrary custom role/profile instructions or force overwrites. Every target must be recognized even if it already matches the proposal. Legacy recognition applies only when the entire record is absent. Global config remains untouched. Explicit global overwrite is separate.

Use the printed private backup and the standard restore command to roll back both native content and the managed record. Later edits block restore. Run the authenticated qualification and paired benchmark after migration; retain the model IDs, effort, catalog date, account scope (without identifying details), and exact kit revision with each private benchmark record.

No automatic upgrade, network catalog retrieval, or paid model turn is performed by these commands. A valid supplied catalog does not establish runtime routing or a model's capability equivalence.
