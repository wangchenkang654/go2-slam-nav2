from pathlib import Path
import concurrent.futures as cf,hashlib,json,subprocess
d=Path(__file__).resolve().parent/'downloads'
t=json.loads((d/'tree.json').read_text())
def part(arg):
    j,i=arg
    dst=d/(j['sha']+'.'+str(i))
    end=min(i+262144,j['size'])-1
    if dst.exists() and dst.stat().st_size==end-i+1:return
    url='https://raw.githubusercontent.com/abizovnuralem/go2_ros2_sdk/'+t['sha']+'/'+j['path']+'?part='+str(i)
    import requests
    for k in range(10):
        try:
            r=requests.get(url+'&attempt='+str(k),headers={'Range':f'bytes={i}-{end}'},timeout=(10,35))
            if r.status_code==206 and len(r.content)==end-i+1:
                dst.write_bytes(r.content)
                print('ok',i,flush=True)
                break
        except requests.RequestException as e:print(str(e)[:65],flush=True)
    assert dst.stat().st_size==end-i+1,dst
jobs=[j for j in t['tree'] if j.get('size',0)>2000000 and not (d/'upstream'/j['path']).exists()]
with cf.ThreadPoolExecutor(5) as pool:
    for i,_ in enumerate(pool.map(part,[(j,n) for j in jobs for n in range(0,j['size'],262144)])):
        if i%20==0:print('segments',i,flush=True)
for j in jobs:
    data=b''.join((d/(j['sha']+'.'+str(n))).read_bytes() for n in range(0,j['size'],262144))
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==j['sha']
    dst=d/'upstream'/j['path']
    if not dst.exists():dst.write_bytes(data)
    print(j['path'],len(data))
