"""Install Codex orchestration profiles and guidance. Requires Python 3.11+."""
import argparse, hashlib, json, os, re, tempfile, tomllib, stat
from pathlib import Path
from copy import deepcopy
os.umask(0o077)
src=Path(__file__).resolve().parent
home=Path.home()
root=Path(os.environ.get('CODEX_HOME') or home/'.codex').expanduser().absolute()
skill=home/'.agents/skills/milestone-delivery'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--apply',action='store_true',help='write changes after validation')
parser.add_argument('--overwrite-defaults',action='store_true',help='opt in to changing five global configuration settings')
parser.add_argument('--restore',type=Path,help='restore backup directory printed at install')
args=parser.parse_args()
def check(ok,msg):
    if not ok: raise SystemExit(str(msg))
check(not (args.restore and args.overwrite_defaults),'--restore and --overwrite-defaults cannot be combined')
def read(p):
    check(not any(q.is_symlink() for q in [p,*p.parents]),f'Symlink path, merge manually: {p}')
    check(not p.exists() or p.is_file(),f'Expected file: {p}')
    return p.read_bytes() if p.exists() else None
def write(p,data,mode):
    if data is None:
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data)
    os.chmod(f.name,mode)
    os.replace(f.name,p)
def merge(data):
    s=(data or b'').decode()
    original=tomllib.loads(s)
    expected=deepcopy(original)
    desired=tomllib.loads((src/'config.toml').read_text())
    a=expected.setdefault('agents',{})
    check(isinstance(a,dict),'Merge [agents] manually')
    check(not ('max_threads' in a and 'max_concurrent_threads_per_session' in a), 'Both concurrency keys present; merge manually')
    for k in ['default_subagent_model','default_subagent_reasoning_effort']:
        if k in a: print('WARNING existing agents.'+k+' retained, unnamed agents may use this default.')
    if not args.overwrite_defaults:
        if a.get('enabled') is False:
            print('WARNING global agents.enabled=false retained; select an orchestration profile to enable agents for that session.')
        print('Leave global config untouched (including unset preferences).')
        return data
    for section,values in [('',{k:v for k,v in desired.items() if k!='agents'}),('agents',desired['agents'])]:
        obj=a if section else expected
        for k,v in values.items():
            if k=='max_concurrent_threads_per_session' and 'max_threads' in obj: k='max_threads'
            if k in obj and obj[k]==v and type(obj[k])==type(v): continue
            print('Set',section+'.'+k if section else k,'=',v)
            line=k+' = '+json.dumps(v)
            if k in obj:
                s,n=re.subn(r'(?m)^[ \t]*'+k+r'[ \t]*=[^#\n]*?(?=[ \t]*(?:#|$))',lambda m:line,s)
                check(n==1,'Ambiguous key, merge manually: '+k)
            elif section:
                h=re.search(r'(?m)^[ \t]*\[agents\][ \t]*(?:#.*)?$',s)
                if h: s=s[:h.end()]+'\n'+line+s[h.end():]
                else: s+='\n[agents]\n'+line+'\n'
            else: s=line+'\n'+s
            obj[k]=v
    check(tomllib.loads(s)==expected,'Unexpected TOML change, merge manually')
    return s.encode()
# Permit upgrades only from the exact files shipped by the original kit.
# Edited copies must be reconciled manually; the backup still records all changes.
previous_policies = {
    "915e6a0ef203fd2877244682c05a1686442f6875126ca19eaf6e38814f180248",
    "9ff403419233511b3a37ed3eb04000b6407f178d73e6aacc2cad962300612836",
}
previous_skill = {
    "SKILL.md": "b2adce09ac4ee5208a3d23b882af6781f6aaf172ff845aa5005fabcc0d66df87",
    "checkpoint.md": "49c546542937f0f12b5f4e13db0f987579e3fb1f2af0bf0f388a23715b5e0274",
}
def digest(data):
    return hashlib.sha256(data).hexdigest()

def merge_policy(existing, desired):
    if desired.strip() in existing: return existing
    heading = b'## Personal engineering defaults'
    if heading in existing:
        start = existing.find(heading)
        check(digest(existing[start:]) in previous_policies,
              'Existing policy differs. Reconcile manually.')
        return existing[:start] + desired
    return existing + b'\n\n' + desired

files={root/'config.toml':src/'config.toml',root/'AGENTS.md':src/'AGENTS.md'}
for p in (src/'agents').glob('*.toml'):
    d=tomllib.loads(p.read_text())
    check(d['name']==p.stem and all(d[k] for k in ['description','developer_instructions','model','model_reasoning_effort']),p)
    files[root/'agents'/p.name]=p
check(len(files)==8,'Expected six agent files')
for name in ('balanced.config.toml','milestone.config.toml'):
    p=src/'profiles'/name
    tomllib.loads(p.read_text())
    files[root/name]=p
for n in ['SKILL.md','checkpoint.md']: files[skill/n]=src/'milestone-delivery'/n
old={p:read(p) for p in files}
modes={p:stat.S_IMODE(p.stat().st_mode) if p.exists() else 0o600 for p in files}
new={}
if args.restore:
    b=args.restore
    for row in json.loads((b/'manifest.json').read_text()):
        p=Path(row['path'])
        check(p in files and old[p]==(b/row['after']).read_bytes(),f'Changed since install or wrong home: {p}')
        new[p]=((b/row['before']).read_bytes() if row['before'] else None,row['mode'])
else:
    check(not (root/'AGENTS.override.md').exists(),'Global AGENTS.override.md shadows AGENTS.md. Reconcile manually.')
    for q in (root/'agents').glob('*.toml'):
        if q not in files: check(tomllib.loads(q.read_text()).get('name') not in {x.stem for x in files if x.parent==root/'agents'},f'Duplicate role: {q}')
    for p,f in files.items():
        v=f.read_bytes()
        if p==root/'config.toml': v=merge(old[p])
        elif p==root/'AGENTS.md' and old[p]:
            v=merge_policy(old[p],v)
        elif p.parent==skill and old[p] is not None:
            check(old[p]==v or digest(old[p])==previous_skill.get(p.name),
                  f'File conflict, merge manually: {p}')
        else: check(old[p] in (None,v),f'File conflict, merge manually: {p}')
        if v!=old[p]: new[p]=(v,0o600)
for p in new: print('Update' if p.exists() else 'Create',p)
if not new: print('No changes.'); raise SystemExit
if not args.apply: print('Preview only. Add --apply to write.'); raise SystemExit
if not args.restore:
    root.mkdir(parents=True,exist_ok=True)
    b=Path(tempfile.mkdtemp(prefix='milestone-backup-',dir=root))
    rows=[]
    for i,p in enumerate(new):
        before=str(i)+'.old' if old[p]!=None else None
        after=str(i)+'.new'
        if before: (b/before).write_bytes(old[p])
        (b/after).write_bytes(new[p][0])
        rows.append(dict(path=str(p),before=before,after=after,mode=modes[p]))
    (b/'manifest.json').write_text(json.dumps(rows,indent=2))
    print('Private backup:',b)
done=[]
try:
    for p,(data,mode) in new.items():
        check(read(p)==old[p],f'Concurrent edit: {p}')
        write(p,data,mode)
        done.append(p)
except BaseException:
    for p in reversed(done): write(p,old[p],modes[p])
    raise
print('Done. Start a new Codex session.')
