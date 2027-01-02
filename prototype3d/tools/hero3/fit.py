"""Reads the grip out of Ahmed's file: lays our bare hand over the closed fist there and bends its fingers until the two skins agree.
-> grip.json : the staff's line in the hand's own measure, and every finger joint's rotation"""
import sys,json
import numpy as np
exec(open("hold.py").read().split("if __name__")[0].replace('sys.argv=["x"]','pass').replace('"C:/Work/GAME/prototype3d/assets/hero3/hero.glb"','"out/hero.glb"'))
from scipy.spatial import cKDTree; from scipy.optimize import least_squares
S=2.041; m=np.load("mw.npz"); V=m["V"]*S; C=m["C"]; NN=m["N"]
# the staff he holds
s=(V[:,0]<-.22*S)&(V[:,1]<.33*S)&(V[:,1]>.05*S); w=V[s]; c0=w.mean(0); ax=np.linalg.svd(w-c0,full_matrices=False)[2][0]; ax*=np.sign(ax[1])
for _ in range(6):                                            # a line in the middle of its skin
    from scipy.optimize import minimize
    f=lambda p:np.std(np.linalg.norm(np.cross(w-(c0+np.r_[p[:3]]),(ax+np.r_[p[3:]])/np.linalg.norm(ax+p[3:])),axis=1)); o=minimize(f,np.zeros(6),method="Powell"); c0=c0+o.x[:3]; ax=(ax+o.x[3:])/np.linalg.norm(ax+o.x[3:]); break
r=np.linalg.norm(np.cross(w-c0,ax),axis=1); t=(w-c0)@ax; print("staff line",ax.round(3),"radius along it",[round(float(np.median(r[abs(t-q)<.03])),4) for q in np.linspace(t.min()+.03,t.max()-.02,7)])
# the skin of the fist
zz=np.load("near.npz"); T,cc_=zz["V"].astype(float),zz["C"]; R_g,B_g=cc_[:,1]/cc_[:,0].clip(1),cc_[:,2]/cc_[:,0].clip(1)
rr=np.linalg.norm(np.cross(T-c0,ax),axis=1); k=(cc_[:,0]>95)&(R_g>.45)&(R_g<.76)&(B_g>.40)&(B_g<.72)&(rr>.0240)&(T[:,1]<.90)&(T[:,0]<-.20); T=T[k]
import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
tr=cKDTree(T); pr=tr.query_pairs(.006,output_type="ndarray"); n,l=cc(sp.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),(len(T),)*2),directed=False); print("lumps",np.sort(np.bincount(l))[::-1][:6]); k=l==np.bincount(l).argmax(); T=T[k]; print("fist",len(T),T.min(0).round(3),T.max(0).round(3))
# ours
Wr=pose(None,0)[1]; jn=[N[i]["name"] for i in J["skins"][0]["joints"]]; p=J["meshes"][N[nm["b_body"]]["mesh"]]["primitives"][0]["attributes"]; X,Jn,Ww=(b.acc(p[q]) for q in ("POSITION","JOINTS_0","WEIGHTS_0")); hb=["hand_r"]+[f"{f}_{k}_r" for f in ("index","middle","ring","pinky","thumb") for k in ("01","02","03")]; hi=[jn.index(q) for q in hb]
sel=(Ww*np.isin(Jn,hi)).sum(1)>.9; X=np.c_[X[sel],np.ones(sel.sum())].astype(float); Jn=Jn[sel].astype(int); Ww=Ww[sel].astype(float); Hi=np.linalg.inv(Wr[nm["hand_r"]]); L0=[np.linalg.inv(Wr[par[nm[q]]])@Wr[nm[q]] if q!="hand_r" else np.eye(4) for q in hb]; rest=[Hi@Wr[nm[q]] for q in hb]; pa=[0]+[0 if q.split("_")[1]=="01" else hb.index(q)-1 for q in hb[1:]]
# metacarpal level: 01 joints hang on the hand itself
for i,q in enumerate(hb[1:],1):
    if q.split("_")[1]=="01": L0[i]=Hi@Wr[nm[q]]
XH=X@Hi.T; remap=np.zeros(len(jn),int); 
for a,q in enumerate(hi): remap[q]=a
JJ=remap[Jn]; WW=Ww*np.isin(Jn,hi); WW/=WW.sum(1,keepdims=True); inv0=np.array([np.linalg.inv(q) for q in rest])
def chain(a):
    """a: 4 fingers x (spread, curl1, curl2, curl3), thumb 9"""
    G=[np.eye(4)]; rv={}
    for f,nme in enumerate(("index","middle","ring","pinky")):
        sp_,c1,c2,c3=a[f*4:f*4+4]; rv[nme]=[Ro.from_rotvec([c1,0,0])*Ro.from_rotvec([0,0,sp_]),Ro.from_rotvec([c2,0,0]),Ro.from_rotvec([c3,0,0])]
    rv["thumb"]=[Ro.from_rotvec(a[16+3*z:19+3*z]) for z in range(3)]; loc=[]
    for i,q in enumerate(hb[1:],1):
        R=np.eye(4); rr_=rv[q.split("_")[0]][int(q.split("_")[1])-1]; R[:3,:3]=rr_.as_matrix(); G.append(G[pa[i]]@L0[i]@R); loc.append(rr_)
    return np.array(G),loc
def place(x):
    G,_=chain(x[6:31]); M_=G@inv0; q=np.einsum("nk,nkij,nj->ni",WW,M_[JJ],XH)[:,:3]*x[31]; return Ro.from_rotvec(x[:3]).apply(q)+x[3:6],G
pen=XH[:,:3]
tt=cKDTree(T); sub=np.random.default_rng(1).choice(len(T),min(1500,len(T)),replace=False); pr0=np.r_[np.radians([0,50,55,35, 0,62,48,38, 0,68,48,35, 0,70,50,30]),np.radians([-5,14,-16,30,0,-4,41,0,17])]
def res(x,wgt):
    q,G=place(x); d1,_=tt.query(q); d2,_=cKDTree(q).query(T[sub]); hide=1.0; e1=np.minimum(d1,.02)*.6*wgt[0]; e2=np.minimum(d2,.03)*1.4
    # the staff's line must run free: no skin inside it
    q3=q; rad=np.linalg.norm(np.cross(q3-c0,ax),axis=1); e3=np.maximum(0,.0215-rad)*1.5
    cu=x[6:31]; lim=np.r_[np.maximum(0,-.1-cu[[1,2,3,5,6,7,9,10,11,13,14,15]]),np.maximum(0,cu[[1,5,9,13]]-1.75),np.maximum(0,cu[[2,6,10,14]]-1.95),np.maximum(0,cu[[3,7,11,15]]-1.45)]*.5
    reg=(cu-pr0)*np.r_[np.tile([.12,.03,.03,.04],4),np.tile([.03,.04,.03],3)]*wgt[1]
    k4=cu[:16].reshape(4,4)[:,1:]; same=((k4-k4.mean(0))*.03*wgt[1]).ravel()
    return np.r_[same,(x[31]-1)*.004,e1/np.sqrt(len(e1)),e2/np.sqrt(len(e2)),e3/np.sqrt(len(e3))*2,lim,reg*.25]
# start: knuckles along the staff, fingers' side away from the arm: many turns are tried
G0,_=chain(pr0); q0=np.einsum("nk,nkij,nj->ni",WW,(G0@inv0)[JJ],XH)[:,:3]; line=(G0[hb.index("index_01_r")]-G0[hb.index("pinky_01_r")])[:3,3]; line/=np.linalg.norm(line); cen=(G0[hb.index("middle_02_r")][:3,3]+G0[hb.index("middle_01_r")][:3,3]+G0[hb.index("middle_03_r")][:3,3])/3
fist=T.mean(0); best=[]
for sg in (-1,):
    a_=line; b_=ax*sg; v=np.cross(a_,b_); K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); R0_=np.eye(3)+K+K@K/(1+a_@b_)
    for fi in np.radians(np.arange(132,192,12)):
        R_=Ro.from_rotvec(ax*fi)*Ro.from_matrix(R0_); x=np.r_[R_.as_rotvec(),fist-R_.apply(q0.mean(0)),pr0,1.]; back=R_.apply(np.array([1.,0,0])); best.append((np.square(res(x,(1,1))).sum()+2e-4*(1+back[0]),sg,np.degrees(fi),x))
best.sort(key=lambda q:q[0]); out=[]
for e,sg,fi,x in best[:2]:
    o=least_squares(res,x,args=((1,1),),max_nfev=25,diff_step=1e-3); out.append((o.cost,sg,fi,o.x)); print("start",round(e*1e6,1),sg,fi,"->",round(o.cost*1e6,2),flush=True)
out.sort(key=lambda q:q[0]); x=least_squares(res,least_squares(res,out[0][3],args=((1,.7),),max_nfev=30,diff_step=5e-4).x,args=((1,.5),),max_nfev=40,diff_step=5e-4).x; q,G=place(x)
d1=tt.query(q)[0]; d2=cKDTree(q).query(T)[0]; print("our skin to his, mm",(np.percentile(d1,[50,90])*1000).round(1),"his to ours",(np.percentile(d2,[50,90])*1000).round(1))
R_=Ro.from_rotvec(x[:3]); l=R_.inv().apply(ax); c=R_.inv().apply(c0-x[3:6]); print('size of his hand against ours',x[31].round(3)); c=c-l*(c@l-np.array([0,.09,0])@l); _,loc=chain(x[6:31])
print("staff in the hand",c.round(4),"along",l.round(3)); print("curls",np.degrees(x[6:22]).reshape(4,4).round(),"thumb",np.degrees(x[22:]).round())
bend={q[:-2]:(Ro.from_matrix(L0[i][:3,:3])*loc[i-1]).as_quat().tolist() for i,q in enumerate(hb) if i}
c=c/x[31]; json.dump({"c":c.tolist(),"line":l.tolist(),"bend":bend,"radius":float(np.median(r[(t>t.max()-.25)]))},open("grip.json","w")); np.savez("fit.npz",T=T,q=q,ax=ax,c0=c0,x=x)
