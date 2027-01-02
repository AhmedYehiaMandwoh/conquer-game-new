import sys; sys.argv=["x"]
from g import G; import numpy as np
from scipy.spatial.transform import Rotation as Ro
b=G("C:/Work/GAME/prototype3d/assets/hero3/hero.glb"); J=b.j; N=J["nodes"]; nm={n["name"]:i for i,n in enumerate(N)}
par={k:i for i,q in enumerate(N) for k in q.get("children",[])}
base={i:[np.array(n.get("translation",[0,0,0]),float),np.array(n.get("rotation",[0,0,0,1]),float),np.array(n.get("scale",[1,1,1]),float)] for i,n in enumerate(N)}
def M(t,r,s): m=np.eye(4); m[:3,:3]=Ro.from_quat(r).as_matrix()*s; m[:3,3]=t; return m
def pose(a,f):
    P={i:list(v) for i,v in base.items()}
    if a is not None:
        for c in a["channels"]:
            s=a["samplers"][c["sampler"]]; o=b.acc(s["output"]); T=b.acc(s["input"]).ravel(); k=min(int(np.searchsorted(T,f/30-1e-4)),len(T)-1); P[c["target"]["node"]][{"translation":0,"rotation":1,"scale":2}[c["target"]["path"]]]=o[k].astype(float)
    W={}
    def w(i):
        if i not in W: W[i]=(w(par[i]) if i in par else np.eye(4))@M(*P[i])
        return W[i]
    for i in range(len(N)): w(i)
    return P,W
if __name__=="__main__":
    np.set_printoptions(precision=3,suppress=True)
    P0,W0=pose(None,0); inv=np.linalg.inv(W0[nm["hand_r"]])
    for n in nm:
        if n.endswith("_r") and n.split("_")[0] in("index","middle","ring","pinky","thumb","hand","lowerarm"): print(n,(inv@W0[nm[n]])[:3,3],"scale",base[nm[n]][2])
    for a in J["animations"]:
        T=int(max(b.acc(s["input"]).max() for s in a["samplers"])*30)
        L=[]; Fi=[]; D=[]
        for f in np.linspace(0,T,7).astype(int):
            P,W=pose(a,f); q=np.linalg.inv(W[nm["hand_r"]])@W[nm["pole"]]; L.append(np.r_[q[:3,3],q[:3,1]/np.linalg.norm(q[:3,1])]); Fi.append(P[nm["middle_01_r"]][1])
            pole=W[nm["pole"]]; h=np.linalg.inv(pole)@np.r_[W[nm["middle_01_l"]][:3,3],1]; D.append([h[1],np.hypot(h[0],h[2])])
        print(a["name"],"pole in hand",np.mean(L,0),"var",np.ptp(L,0).max().round(3),"finger",np.ptp(Fi,0).max().round(3),"left (along,off)",np.round(D,2).tolist())
