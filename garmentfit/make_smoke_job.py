"""Public procedural smoke: expanding body inside a cloth tube, no private data."""
import json, math, sys
from pathlib import Path
from moving_body import write_obj

def tube(radius, length, n, rings, capped):
    v=[(radius*math.cos(2*math.pi*i/n),-length/2+length*j/(rings-1),radius*math.sin(2*math.pi*i/n)) for j in range(rings) for i in range(n)]
    f=[]
    for j in range(rings-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;c=b+n;d=a+n
            f.extend(((a,d,c),(a,c,b)))
    if capped:
        lo=len(v); v.append((0,-length/2,0)); hi=len(v); v.append((0,length/2,0))
        for i in range(n):
            f.extend(((lo,i,(i+1)%n),(hi,(rings-1)*n+(i+1)%n,(rings-1)*n+i)))
    return v,f

p=Path(sys.argv[1]);p.mkdir()
v,f=tube(.085,.18,24,6,False);write_obj(p/"cloth.obj",v,f)
for i in range(9):
    v,f=tube(.072+(.090-.072)*i/8,.26,24,6,True)
    write_obj(p/("body_%04d.obj"%i),v,f)
(p/"job.json").write_text(json.dumps({"schema":1,"units":"m","initial_clearance_audited":True,"steps":8,"dt":.02,"thickness":.0003,"barrier_distance":.001,"strain_limit":1.15}))
