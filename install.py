"""Install Codex orchestration profiles and guidance. Requires Python 3.11+."""
import argparse, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
from installation import destinations, plan_install
from transactions import check, execute, plan_restore
from model_registry import KIT as src, load_registry, targets, check_catalog


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='write changes after validation')
    parser.add_argument('--overwrite-defaults', action='store_true', help='opt in to changing five global configuration settings')
    parser.add_argument('--registry', type=Path, default=src / 'models.toml', help='explicit local model registry')
    parser.add_argument('--catalog', type=Path, help='complete user-supplied model/list JSON result')
    parser.add_argument('--check-models', action='store_true', help='compare rendered model/effort pairs with --catalog; read only')
    parser.add_argument('--update-models', action='store_true', help='preview model-only changes to unmodified kit-managed files; requires --catalog')
    parser.add_argument('--restore', type=Path, help='restore backup directory printed at install')
    args = parser.parse_args()
    check(not (args.restore and (args.overwrite_defaults or args.update_models or args.check_models)), '--restore cannot be combined with migration, check or overwrite options')
    check(not (args.check_models and (args.apply or args.overwrite_defaults or args.update_models)), '--check-models is read only')
    check(not (args.update_models and args.overwrite_defaults), 'Migrate managed files separately from opt-in global changes')
    check(not ((args.check_models or args.update_models) and (not args.catalog)), 'Provide --catalog for model checks and migrations')
    check(not (args.apply and (not args.restore) and (args.registry.resolve() != (src / 'models.toml').resolve()) and (not args.catalog)), 'Supply --catalog before applying a custom registry')
    return args


def main():
    args = parse_args()
    os.umask(0o077)
    home = Path.home()
    root = Path(os.environ.get('CODEX_HOME') or home / '.codex').expanduser().absolute()
    skill = home / '.agents/skills/milestone-delivery'
    files, managed = destinations(root, skill)
    if args.restore:
        current, changes = plan_restore(args.restore, files)
    else:
        rendered = targets(load_registry(args.registry))
        if args.catalog:
            check_catalog(args.catalog, rendered)
        if args.check_models:
            return
        current, changes = plan_install(root, files, managed, rendered, args.update_models, args.overwrite_defaults)
    execute(root, current, changes, args.apply, args.restore)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f'Installation failed: {exc}')
