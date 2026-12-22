"""Build shallow, byte-verified Git checkouts from the public GitHub API objects."""
from pathlib import Path
import datetime as dt,hashlib,zlib,subprocess as sp,json,itertools,sys
root=Path(__file__).resolve().parent
d=root/'downloads'
def read(f):return json.loads((d/f).read_text('utf8'))
def git(path,*args):
    return sp.check_output(['git','-C',str(path),*args]).decode().strip()
def obj(kind,data):return kind.encode()+b' '+str(len(data)).encode()+b'\0'+data
def digest(kind,data):return hashlib.sha1(obj(kind,data)).hexdigest()
def commit(c):
    ver=c['verification']
    if ver['payload']:
        a,b=ver['payload'].split('\n\n',1)
        for sig in (ver['signature'],ver['signature'].rstrip('\n')):
            buf=(a+'\ngpgsig '+sig.replace('\n','\n ')+'\n\n'+b).encode()
            if digest('commit',buf)==c['sha']:return buf
    else:
        # API dates are UTC. Only accept exact original commit hash.
        def field(k,tz):
            a=c[k];ts=int(dt.datetime.fromisoformat(a['date'].replace('Z','+00:00')).timestamp())
            return f"{k} {a['name']} <{a['email']}> {ts} {tz}\n"
        zones=['%s%02d%02d'%('+' if n>=0 else '-',abs(n)//4,abs(n)%4*15) for n in range(-48,57)]
        for a,b in itertools.product(zones,repeat=2):
            hdr='tree '+c['tree']['sha']+'\n'+''.join('parent '+p['sha']+'\n' for p in c['parents'])
            buf=(hdr+field('author',a)+field('committer',b)+'\n'+c['message']).encode()
            for tail in (b'\n',b''):
                if digest('commit',buf+tail)==c['sha']:return buf+tail
    raise ValueError(c['sha'])
def build(dst,tree,c,folder,repo,branch):
    rows=tree['tree'];buf=commit(c)
    assert c['sha']==tree['sha']
    assert not dst.exists() or not any(dst.iterdir())
    dst.mkdir(parents=True,exist_ok=True)
    git(dst,'init','-q','-b',branch)
    git(dst,'config','core.autocrlf','false')
    def save(kind,data,sha):
        assert digest(kind,data)==sha,(kind,sha)
        f=dst/'.git'/'objects'/sha[:2]/sha[2:]
        f.parent.mkdir(exist_ok=True)
        if not f.exists():f.write_bytes(zlib.compress(obj(kind,data)))
    for x in rows:
        if x['type']=='blob':save('blob',(folder/x['path']).read_bytes(),x['sha'])
    for entry in [*filter(lambda k:k['type']=='tree',rows),{'path':'','sha':c['tree']['sha']}]:
        data=b''
        for x in rows:
            parent,_,name=x['path'].rpartition('/')
            if parent==entry['path']:
                data+=x['mode'].lstrip('0').encode()+b' '+name.encode()+b'\0'+bytes.fromhex(x['sha'])
        save('tree',data,entry['sha'])
    save('commit',buf,c['sha'])
    (dst/'.git'/'shallow').write_text(c['sha']+'\n',encoding='ascii')
    git(dst,'remote','add','origin','https://github.com/'+repo+'.git')
    git(dst,'update-ref','HEAD',c['sha'])
    git(dst,'update-ref','refs/remotes/origin/'+branch,c['sha'])
    git(dst,'read-tree','HEAD')
    git(dst,'checkout-index','-a')
    print(git(dst,'rev-parse','HEAD'),git(dst,'fsck','--full'))
if __name__=='__main__':
    t=read('tree.json');s=read('aioice_tree.json');a=read('commit.json');b=read('subcommit.json')
    print(len(commit(a)),len(commit(b)))
    sub=next(x['path'] for x in t['tree'] if x['type']=='commit')
    src=d/'upstream';dest=root.parent/'go2_ros2_sdk'
    missing=[]
    for directory,meta in [(src,t),(src/sub,s)]:
        for x in meta['tree']:
            if x['type']!='blob':continue
            path=directory/x['path']
            if not path.exists() or digest('blob',path.read_bytes())!=x['sha']:missing.append(x['path'])
    print('Missing or mismatched:',missing)
    if not missing and '--install' in sys.argv:
        build(dest,t,a,src,'abizovnuralem/go2_ros2_sdk','master')
        build(dest/sub,s,b,src/sub,'legion1581/aioice','go2')
        git(dest,'submodule','init')
        print(git(dest,'submodule','status','--recursive'))
        assert not git(dest,'status','--porcelain')
