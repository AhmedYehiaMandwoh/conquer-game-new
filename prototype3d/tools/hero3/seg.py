import numpy as np,glob; from g import *; from PIL import Image
S=2.041; g=G("wand.glb"); p=g.j["meshes"][0]["primitives"][0]; a=p["attributes"]; V=g.acc(a["POSITION"]).astype(np.float32)*S; UV=g.acc(a["TEXCOORD_0"]); 
k=np.linalg.norm(V-np.array([-.143,.4,.062])*S,axis=1)<.16; t=np.asarray(Image.open(glob.glob("wtex_basecolor*")[0]).convert("RGB")); s=t.shape[0]
id_=np.full(len(V),-1); id_[k]=np.arange(k.sum()); F=g.acc(p["indices"]).reshape(-1,3).astype(int); F=id_[F]; F=F[(F>=0).all(1)]
C=t[np.clip((UV[k,1]*s).astype(int),0,s-1),np.clip((UV[k,0]*s).astype(int),0,s-1)].astype(float); np.savez("near.npz",V=V[k],C=C,F=F); print(k.sum(),len(F))
# the lone staff
d=np.load("mw.npz"); w=d["V"][d["V"][:,0]>.33]*S; c=(w.min(0)+w.max(0))/2; r=np.hypot(w[:,0]-c[0],w[:,2]-c[2])
for y in np.arange(w[:,1].min()+.02,w[:,1].max(),.1): q=abs(w[:,1]-y)<.03; print(round(y,2),r[q].max().round(4) if q.any() else None,end=" | ")
