"""The staff of Ahmed's file: the one that stands by itself there, laid out anew round and along, its carving kept as a picture. -> wand.npz, out/staff_*.png
Its thickness and length are those of the staff in the figure's hand."""
import numpy as np,glob; from g import *; from PIL import Image; from scipy.ndimage import distance_transform_edt,gaussian_filter,gaussian_filter1d
S=2.041; FAT=.92; LONG=2.34; LOW=-.98; W_,H_=768,4096; CAP=40
g=G("wand.glb"); p=g.j["meshes"][0]["primitives"][0]; a=p["attributes"]; V=g.acc(a["POSITION"]).astype(np.float64); UV=g.acc(a["TEXCOORD_0"]).astype(float); F=g.acc(p["indices"]).reshape(-1,3).astype(int); F=F[(V[F][:,:,0]>.333).all(1)]; V=V*S
T=V[F]; lo,hi=T.reshape(-1,3).min(0),T.reshape(-1,3).max(0); cx,cz=(lo[0]+hi[0])/2,(lo[2]+hi[2])/2; print("faces",len(F),"tall",hi[1]-lo[1])
rng=np.random.default_rng(0); area=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1); N_=14_000_000; pick=np.repeat(np.arange(len(F)),np.maximum(1,np.round(area/area.sum()*N_).astype(int))); u,v=rng.random((2,len(pick))); k=u+v>1; u[k],v[k]=1-u[k],1-v[k]; w=np.stack([1-u-v,u,v],1)
P=np.einsum("ij,ijk->ik",w,T[pick]); Q=np.einsum("ij,ijk->ik",w,UV[F[pick]]); x,y,z=P[:,0]-cx,P[:,1]-lo[1],P[:,2]-cz; r=np.hypot(x,z); L=hi[1]-lo[1]
row=(1-y/L)*(H_-2*CAP)+CAP; rim=.030
top=(y>L-.006)&(r<rim); bot=(y<.006)&(r<rim); row[top]=r[top]/rim*CAP; row[bot]=H_-r[bot]/rim*CAP
iu=((-np.arctan2(z,x)/(2*np.pi))%1*W_).astype(int)%W_; iv=row.astype(int).clip(0,H_-1); code=iv*W_+iu; o=np.argsort(r if 1 else r,kind="stable"); code=code[o]   # the outermost is written last
def lay(val):
    out=np.zeros((H_*W_,)+val.shape[1:]); out[code]=val[o]; return out.reshape((H_,W_)+val.shape[1:])
full=np.zeros(H_*W_,bool); full[code]=True; full=full.reshape(H_,W_); near=distance_transform_edt(~np.hstack([full]*3),return_distances=False,return_indices=True)[:,:,W_:2*W_]; near[1]%=W_; print("texels hit",full.mean().round(3))
fill=lambda m:m[near[0],near[1]]
def pic(n):
    t=np.asarray(Image.open(glob.glob("wtex_"+n+".*")[0]).convert("RGB")); s=t.shape[0]; return fill(lay(t[np.clip((Q[:,1]*s).astype(int),0,s-1),np.clip((Q[:,0]*s).astype(int),0,s-1)].astype(np.float32)))
col=pic("basecolor"); rm=pic("rm"); R=fill(lay(r.astype(np.float32)[:,None]))[...,0]
# the shape: one radius for every height
ys=(1-(np.arange(CAP,H_-CAP)+.5-CAP)/(H_-2*CAP))*L; prof=np.median(R[CAP:H_-CAP],1); g0=gaussian_filter1d(prof,3)
keep=[0]; 
for i in range(1,len(ys)):                                     # a ring wherever the outline leaves the straight line
    a_=keep[-1]; t=np.linspace(0,1,i-a_+1); 
    if np.abs(g0[a_:i+1]-(g0[a_]*(1-t)+g0[i]*t)).max()>.0007 or i-a_>420: keep.append(i-1)
keep.append(len(ys)-1); keep=np.unique(keep); print("rings",len(keep))
gold=.49
def high(y):                                                   # ends keep their measure, the wood between them is drawn out
    e=gold*FAT; k=(LONG-2*e)/(L-2*gold); return LOW+np.where(y<gold,y*FAT,np.where(y>L-gold,LONG-(L-y)*FAT,e+(y-gold)*k))
base=np.interp(np.arange(len(ys)),keep,g0[keep]); rel=gaussian_filter(R[CAP:H_-CAP]-base[:,None],(.8,.8),mode=("nearest","wrap"))
du=np.gradient(np.hstack([rel[:,-2:],rel,rel[:,:2]]),axis=1)[:,2:-2]/(2*np.pi*base[:,None]/W_); dy=-np.gradient(rel,axis=0)/(L/(H_-2*CAP)); n=np.dstack([-du,-dy,np.ones_like(du)]); n/=np.linalg.norm(n,axis=2,keepdims=True); nor=np.zeros((H_,W_,3)); nor[...,2]=1; nor[CAP:H_-CAP]=n
im=lambda m,f:Image.fromarray(m.clip(0,255).astype(np.uint8)).save("out/"+f)
im(col,"staff_albedo.png"); im((nor*.5+.5)*255,"staff_normal.png"); im(np.dstack([rm[...,1],rm[...,2],np.zeros_like(R)]),"staff_rmg.png")
SIDE=24; th=np.arange(SIDE+1)/SIDE*2*np.pi; pos,nrm,uv,fc=[],[],[],[]
yk,rk=high(ys[keep]),g0[keep]*FAT; sl=np.gradient(rk,yk)
for i,kp in enumerate(keep):
    for t in th: c,s=np.cos(-t),np.sin(-t); pos.append([rk[i]*c,yk[i],rk[i]*s]); q=np.array([c,-np.clip(sl[i],-1.5,1.5),s]); nrm.append(q/np.linalg.norm(q)); uv.append([t/2/np.pi,(CAP+kp+.5)/H_])
m=SIDE+1
for i in range(len(keep)-1):
    for j in range(SIDE): a_,b_=i*m+j,(i+1)*m+j; fc+=[[a_,b_,b_+1],[a_,b_+1,a_+1]]
for i,sg,v0 in ((0,1,0),(len(keep)-1,-1,1)):                   # the flat ends
    s0=len(pos)
    for t in th: pos.append([rk[i]*np.cos(-t),yk[i],rk[i]*np.sin(-t)]); nrm.append([0,sg,0]); uv.append([t/2/np.pi,abs(v0-min(1,rk[i]/FAT/rim)*(CAP-1)/H_)])
    for t in th: pos.append([0,yk[i],0]); nrm.append([0,sg,0]); uv.append([t/2/np.pi,abs(v0-.5/H_)])
    for j in range(SIDE): fc.append([s0+j,s0+j+1,s0+m+j][::sg])
pos,nrm,uv,fc=np.array(pos),np.array(nrm),np.array(uv),np.array(fc); fn=np.cross(pos[fc[:,1]]-pos[fc[:,0]],pos[fc[:,2]]-pos[fc[:,0]]); bad=(fn*nrm[fc].mean(1)).sum(1)<0; print("turned faces",bad.sum(),"of",len(fc)); fc[bad]=fc[bad][:,::-1]
np.savez("wand.npz",pos=pos,nrm=nrm,uv=uv,fc=fc); print("staff",pos.min(0),pos.max(0),"shaft radius",np.interp([0,.1,-.3],yk[::-1],rk[::-1]).round(4))
