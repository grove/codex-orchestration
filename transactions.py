"""File snapshots, recoverable backups and atomic replacement."""
import json, os, stat, tempfile
from pathlib import Path


def check(ok, msg):
    if not ok:
        raise SystemExit(str(msg))


def read(p):
    check(not any((q.is_symlink() for q in [p, *p.parents])), f'Symlink path, merge manually: {p}')
    check(not p.exists() or p.is_file(), f'Expected file: {p}')
    return p.read_bytes() if p.exists() else None


def write(p, data, mode):
    if data is None:
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = tempfile.NamedTemporaryFile(dir=p.parent, delete=False)
    try:
        with temp:
            temp.write(data)
        os.chmod(temp.name, mode)
        os.replace(temp.name, p)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def snapshot(p):
    data = read(p)
    return (data, stat.S_IMODE(p.stat().st_mode) if data is not None else 0o600)


def plan_restore(backup, allowed):
    current, changes = ({}, {})
    for row in json.loads((backup / 'manifest.json').read_text()):
        path = Path(row['path'])
        check(path in allowed and path not in current, f'Unexpected restore target or wrong home: {path}')
        before = (backup / row['before']).read_bytes() if row['before'] else None
        original = (before, row['mode'])
        installed = ((backup / row['after']).read_bytes(), 0o600)
        current[path] = snapshot(path)
        if current[path] == original:
            continue
        check(current[path] == installed, f'Changed since install or wrong home: {path}')
        changes[path] = original
    return (current, changes)


def execute(root, current, new, apply, restore):
    for p, (data, mode) in new.items():
        print('Remove' if data is None else 'Update' if current[p][0] is not None else 'Create', p)
    old = {p: v[0] for p, v in current.items()}
    modes = {p: v[1] for p, v in current.items()}
    if not new:
        print('No changes.')
        return
    if not apply:
        print('Preview only. Add --apply to write.')
        return
    if not restore:
        root.mkdir(parents=True, exist_ok=True)
        b = Path(tempfile.mkdtemp(prefix='milestone-backup-', dir=root))
        rows = []
        for i, p in enumerate(new):
            before = str(i) + '.old' if old[p] is not None else None
            after = str(i) + '.new'
            if before:
                (b / before).write_bytes(old[p])
            (b / after).write_bytes(new[p][0])
            rows.append(dict(path=str(p), before=before, after=after, mode=modes[p]))
        (b / 'manifest.json').write_text(json.dumps(rows, indent=2))
        print('Private backup:', b, flush=True)
    done = []
    try:
        for p, (data, mode) in new.items():
            check(snapshot(p) == current[p], f'Concurrent edit: {p}')
            write(p, data, mode)
            done.append(p)
    except BaseException:
        for p in reversed(done):
            try:
                check(snapshot(p) == new[p], 'Concurrent edit')
                write(p, *current[p])
            except (OSError, SystemExit) as error:
                print(f'Rollback incomplete for {p}, reconcile manually: {error}')
        raise
    print('Done. Start a new Codex session.')
