import concurrent.futures as cf, pathlib, hashlib, json, time, subprocess
P=pathlib.Path
d=P(__file__).resolve().parent/'downloads'
tree=json.loads((d/'tree.json').read_text())
def curl(url,f):
    subprocess.run(['curl.exe','-fsSL','--connect-timeout','12','--max-time','400','--retry','2','-o',str(f),url],check=True)
def get(arg):
    repo,rev,dest,j=arg
    rel=P(j['path'])
    assert not rel.is_absolute() and '..' not in rel.parts and '.git' not in rel.parts
    dst=dest/rel
    dst.parent.mkdir(exist_ok=True,parents=True)
    def ok(f):
        if not f.exists(): return False
        data=f.read_bytes()
        return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==j['sha']
    if ok(dst): return
    tmp=dst.with_suffix(dst.suffix+'.part')
    for route in [f'https://raw.githubusercontent.com/{repo}/{rev}/',f'https://cdn.jsdelivr.net/gh/{repo}@{rev}/']:
        try:
            curl(route+rel.as_posix(),tmp)
            if ok(tmp):
                tmp.rename(dst);return
        except Exception as ex:print(str(ex)[:160],flush=True)
    raise RuntimeError(rel)
def jobs(t,repo,dst):
    assert not t.get('truncated')
    return [(repo,t['sha'],dst,e) for e in t['tree'] if e['type']=='blob']
with cf.ThreadPoolExecutor(10) as pool:
    sub=next(x for x in tree['tree'] if x['type']=='commit')
    main=d/'upstream'
    items=jobs(tree,'abizovnuralem/go2_ros2_sdk',main)
    pending=[pool.submit(get,x) for x in sorted(items,key=lambda x:(x[3]['size']>100000,not x[3]['path'].endswith(('.py','.yaml','.md','.xml'))))]
    s=d/'aioice_tree.json'
    if not s.exists():curl('https://api.github.com/repos/legion1581/aioice/git/trees/'+sub['sha']+'?recursive=1',s)
    st=json.loads(s.read_text())
    assert st['sha']==sub['sha'] and not any(x['type']=='commit' for x in st['tree'])
    pending += [pool.submit(get,x) for x in jobs(st,'legion1581/aioice',main/sub['path'])]
    errors=[]
    for i,f in enumerate(cf.as_completed(pending)):
        if f.exception(): errors.append(str(f.exception()))
        if i%25==0:print(i,len(pending),errors,flush=True)
    print(len(pending),'verified, failures:',errors)
    assert not errors
