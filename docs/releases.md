# Versioning and releases

`VERSION` records the intended version of the source tree. `CHANGELOG.md` summarizes changes. Versions follow MAJOR.MINOR.PATCH: incompatible behavior or installer changes, backward-compatible features, and fixes respectively.

Before publishing a release:

- Confirm the version, changelog and release notes agree.
- Run the offline installer and CLI validations against the exact candidate.
- Inspect the macOS/Linux CI results and record any unavailable checks.
- Complete the authenticated qualification in [validation.md](validation.md). Mark outstanding checks explicitly; do not market unobserved routing or usage savings.
- Review the exact files and test results. Ensure no personal configs, auth files, backups, sensitive logs, or benchmarks with private evidence are present.
- After approval, create a GitHub release with a matching `vMAJOR.MINOR.PATCH` tag on the verified commit. Include installation, upgrade and rollback instructions and validation limitations. Do not create a tag until its release boundary is authorized.

Version 0.3.0 is a candidate pending authenticated qualification. A version file alone does not mean a GitHub release or tag exists.
