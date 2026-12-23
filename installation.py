"""Plan personal configuration changes without writing files."""
from copy import deepcopy
import hashlib, json, re, tomllib
from model_registry import KIT as src
from transactions import snapshot, check


def merge(data, rendered, overwrite_defaults):
    s = (data or b'').decode()
    original = tomllib.loads(s)
    expected = deepcopy(original)
    desired = tomllib.loads(rendered['config.toml'].decode())
    a = expected.setdefault('agents', {})
    check(isinstance(a, dict), 'Merge [agents] manually')
    check(not ('max_threads' in a and 'max_concurrent_threads_per_session' in a), 'Both concurrency keys present; merge manually')
    for k in ['default_subagent_model', 'default_subagent_reasoning_effort']:
        if k in a:
            print('WARNING existing agents.' + k + ' retained, unnamed agents may use this default.')
    if not overwrite_defaults:
        if a.get('enabled') is False:
            print('WARNING global agents.enabled=false retained; select an orchestration profile to enable agents for that session.')
        print('Leave global config untouched (including unset preferences).')
        return data
    for section, values in [('', {k: v for k, v in desired.items() if k != 'agents'}), ('agents', desired['agents'])]:
        obj = a if section else expected
        for k, v in values.items():
            if k == 'max_concurrent_threads_per_session' and 'max_threads' in obj:
                k = 'max_threads'
            if k in obj and obj[k] == v and (type(obj[k]) == type(v)):
                continue
            print('Set', section + '.' + k if section else k, '=', v)
            line = k + ' = ' + json.dumps(v)
            if k in obj:
                s, n = re.subn('(?m)^[ \\t]*' + k + '[ \\t]*=[^#\\n]*?(?=[ \\t]*(?:#|$))', lambda m: line, s)
                check(n == 1, 'Ambiguous key, merge manually: ' + k)
            elif section:
                h = re.search('(?m)^[ \\t]*\\[agents\\][ \\t]*(?:#.*)?$', s)
                if h:
                    s = s[:h.end()] + '\n' + line + s[h.end():]
                else:
                    s += '\n[agents]\n' + line + '\n'
            else:
                s = line + '\n' + s
            obj[k] = v
    check(tomllib.loads(s) == expected, 'Unexpected TOML change, merge manually')
    return s.encode()


# Permit upgrades only from the exact files shipped by the original kit.
# Edited copies must be reconciled manually; the backup still records all changes.
previous_policies = {
    "af4df963d8337323ca7426784002cd076a9daa49dd48c46bd200139c864a8f68",  # merged 0.4.0 / PR #1
    "915e6a0ef203fd2877244682c05a1686442f6875126ca19eaf6e38814f180248",
    "9ff403419233511b3a37ed3eb04000b6407f178d73e6aacc2cad962300612836",
    "7e647c881b420d62025593964b1875fd643a51e47e98e4200a3d97c70096e3c5",
}
previous_skill = {
    "SKILL.md": "b2adce09ac4ee5208a3d23b882af6781f6aaf172ff845aa5005fabcc0d66df87",
    "checkpoint.md": "49c546542937f0f12b5f4e13db0f987579e3fb1f2af0bf0f388a23715b5e0274",
}



def digest(data):
    return hashlib.sha256(data).hexdigest()


def merge_policy(existing, desired):
    if desired.strip() in existing:
        return existing
    heading = b'## Personal engineering defaults'
    if heading in existing:
        start = existing.find(heading)
        check(digest(existing[start:]) in previous_policies, 'Existing policy differs. Reconcile manually.')
        return existing[:start] + desired
    return existing + b'\n\n' + desired


previous_checkpoint = '040df1e482366000426838571afd2a56b44db446b6174c2bd04ac8568f3aff57'
# Exact files shipped at the merged 0.4.0/PR #1 baseline.
pre_compat_skill = {
    "SKILL.md": "1143bb7926695299e43bbb7e4065d916d241dd6048642316899adc70a95f03a3",
    "checkpoint.md": "180c070a023cc1db298c84c7cf6812f221475256485900ab52634b0f5c4fdd06",
}


def destinations(root, skill):
    files = {root / 'config.toml': src / 'config.toml', root / 'AGENTS.md': src / 'AGENTS.md'}
    for p in (src / 'agents').glob('*.toml'):
        files[root / 'agents' / p.name] = p
    check(len(files) == 8, 'Expected six agent files')
    for name in ('balanced.config.toml', 'milestone.config.toml'):
        p = src / 'profiles' / name
        files[root / name] = p
    for n in ['SKILL.md', 'checkpoint.md']:
        files[skill / n] = src / 'milestone-delivery' / n
    managed = {p: f.relative_to(src).as_posix() for p, f in files.items() if f.parent in (src / 'agents', src / 'profiles')}
    state_path = root / 'orchestration-managed.json'
    files[state_path] = None
    return (files, managed)


def plan_install(root, files, managed, rendered, migrate, overwrite):
    state_path = root / 'orchestration-managed.json'
    selected = [*managed, state_path] if migrate else files
    current = {p: snapshot(p) for p in selected}
    old = {p: v[0] for p, v in current.items()}
    new = {}
    if not migrate:
        check(not (root / 'AGENTS.override.md').exists(), 'Global AGENTS.override.md shadows AGENTS.md. Reconcile manually.')
    for q in (root / 'agents').glob('*.toml'):
        if q not in files:
            check(tomllib.loads(q.read_text()).get('name') not in {x.stem for x in files if x.parent == root / 'agents'}, f'Duplicate role: {q}')
    state = {}
    if old[state_path] is not None:
        try:
            record = json.loads(old[state_path])
            check(record.get('schema') == 1 and isinstance(record.get('files'), dict), 'Invalid managed-file record')
            state = record['files']
            check(set(state) <= set(managed.values()) and all((isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) for v in state.values())), 'Invalid managed-file record')
        except (ValueError, AttributeError, TypeError) as exc:
            raise SystemExit(f'Invalid managed-file record: {exc}')
    new_state = {}
    for p in selected:
        f = files[p]
        if p == state_path:
            continue
        if p in managed:
            name = managed[p]
            v = rendered[name]
            if name.startswith('agents/'):
                d = tomllib.loads(v.decode())
                check(d['name'] == p.stem and all((d[k] for k in ['description', 'developer_instructions', 'model', 'model_reasoning_effort'])), p)
            existing = old[p]
            if migrate:
                check(existing is not None, f'Missing migration target: {p}. Install separately.')
                legacy = src / 'tests/fixtures/v0.3.0' / (name + '.fixture')
                known = state.get(name) == digest(existing) if old[state_path] is not None else legacy.is_file() and legacy.read_bytes() == existing
                check(known, f'Unmanaged or edited migration target: {p}. Reconcile manually.')
            if existing is not None and existing != v:
                check(migrate, f'Managed file conflict: {p}. Review --update-models with a catalog.')
                before = tomllib.loads(existing.decode())
                after = tomllib.loads(v.decode())
                for key in ('model', 'model_reasoning_effort'):
                    old_value = before.pop(key, None)
                    new_value = after.pop(key, None)
                    if old_value != new_value:
                        print(f'Migrate {name}: {key} {old_value} -> {new_value}')
                check(before == after, f'Non-model changes in {p}; reconcile manually')
            new_state[name] = digest(v)
            if v != existing:
                new[p] = (v, 0o600)
            continue
        v = f.read_bytes()
        if p == root / 'config.toml':
            v = merge(old[p], rendered, overwrite)
        elif p == root / 'AGENTS.md' and old[p]:
            v = merge_policy(old[p], v)
        elif f.parent == src / 'milestone-delivery' and old[p] is not None:
            allowed = {previous_skill[p.name], pre_compat_skill[p.name]}
            if p.name == 'checkpoint.md':
                allowed.add(previous_checkpoint)
            check(old[p] == v or digest(old[p]) in allowed, f'File conflict, merge manually: {p}')
        else:
            check(old[p] in (None, v), f'File conflict, merge manually: {p}')
        if v != old[p]:
            new[p] = (v, 0o600)
    state_bytes = (json.dumps({'schema': 1, 'files': new_state}, indent=2, sort_keys=True) + '\n').encode()
    if state_bytes != old[state_path]:
        new[state_path] = (state_bytes, 0o600)
    return (current, new)
