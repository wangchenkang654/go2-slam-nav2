"""Pad an axis-aligned Nav2 trinary grid with unknown cells; preserve source and world coordinates."""
from pathlib import Path
import numpy as np
import yaml,sys,math
src=Path(sys.argv[1])
m=yaml.safe_load(src.read_text())
assert m['mode']=='trinary' and not m['negate'] and m['origin'][2]==0
with (src.parent/m['image']).open('rb') as f:
    assert f.readline().strip()==b'P5'
    dims=f.readline()
    while dims.startswith(b'#'):dims=f.readline()
    w,h=map(int,dims.split())
    assert int(f.readline())==255
    ar=np.frombuffer(f.read(),dtype='u1').reshape(h,w)
assert set(np.unique(ar))<={0,205,254}
r=m['resolution']
count=math.ceil(1./r)
grid=np.pad(ar,count,constant_values=205)
for k in [0,1]:m['origin'][k]-=count*r
m['free_thresh']=0.19
dst=src.parent.parent/src.name
m['image']=dst.with_suffix('.pgm').name
with dst.with_suffix('.pgm').open('xb') as f:
    f.write(f'P5\n{grid.shape[1]} {grid.shape[0]}\n255\n'.encode()+grid.tobytes())
with dst.open('x') as f:yaml.safe_dump(m,f,sort_keys=False)
print('grid',grid.shape,'free',int(np.sum(grid==254)),'unknown',int(np.sum(grid==205)))
