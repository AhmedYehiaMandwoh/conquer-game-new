"""Two bodies of one Monkey King, both from Tripo after Ahmed's pictures: in plain cloth and in full armour, on the skeleton and the
moves he already has. make2.py : m.npz + md.npz + old_hero.glb -> out/hero.glb"""
import sys,json,struct,os
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.csgraph import connected_components as cc,dijkstra
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import g as gl
from g import G
OUT="out/"; OLD="old_hero.glb"
ss=lambda t:(lambda k:k*k*(3-2*k))(np.clip(t,0,1))
b=G(OLD); J=b.j
par={k:i for i,q_ in enumerate(J["nodes"]) for k in q_.get("children",[])}
def R(q_): X,Y,Z,W_=q_; return np.array([[1-2*(Y*Y+Z*Z),2*(X*Y-Z*W_),2*(X*Z+Y*W_)],[2*(X*Y+Z*W_),1-2*(X*X+Z*Z),2*(Y*Z-X*W_)],[2*(X*Z-Y*W_),2*(Y*Z+X*W_),1-2*(X*X+Y*Y)]])
def local(i):
    q_=J["nodes"][i]; m_=np.eye(4); m_[:3,:3]=R(q_.get("rotation",[0,0,0,1]))*np.array(q_.get("scale",[1,1,1])); m_[:3,3]=q_.get("translation",[0,0,0]); return m_
def world(i): return world(par[i])@local(i) if i in par else local(i)
JN=J["skins"][0]["joints"]; name=[J["nodes"][i]["name"] for i in JN]; ix={k:i for i,k in enumerate(name)}; NB=len(name)
rest={k:world(JN[i]) for k,i in ix.items()}

NB=len(name); LOOSE=("cape","plume","tail")
def source(pre):
    SV,SW=[],[]
    for nd in J["nodes"]:
        if "mesh" not in nd or nd["name"] in ("staff","g_cape","b_tail","g_plume","b_hair") or not nd["name"].startswith(pre): continue
        for p_ in J["meshes"][nd["mesh"]]["primitives"]:
            a=p_["attributes"]; v=b.acc(a["POSITION"]).astype(float); j=b.acc(a["JOINTS_0"]).astype(int); w=b.acc(a["WEIGHTS_0"]).astype(float)
            d=np.zeros((len(v),NB))
            for k in range(4): np.add.at(d,(np.arange(len(v)),j[:,k]),w[:,k])
            SV.append(v); SW.append(d)
    SV=np.concatenate(SV); SW=np.concatenate(SW)
    for k in range(NB):
        if name[k].startswith(LOOSE+("pole",)): SW[:,k]=0
    return SV,SW/np.maximum(SW.sum(1,keepdims=True),1e-9)
armish=[k for k in range(NB) if name[k][:-2] in("upperarm","lowerarm","hand") or name[k].split("_")[0] in("index","middle","ring","pinky","thumb")]
bones={}
class Body:
    def __init__(s,file,shift,knots,dirs):
        m=np.load(file); s.V,s.UV,s.F,s.N,s.C=(m[k] for k in "V UV F N C".split())
        q,first,inv=np.unique(np.round(s.V*2e4).astype(np.int64),axis=0,return_index=True,return_inverse=True); s.inv=inv.ravel(); s.f=s.inv[s.F]; s.P=s.V[first]; n=s.n=len(s.P)
        c=np.zeros((n,3)); np.add.at(c,s.inv,s.C); s.c=c/np.bincount(s.inv)[:,None]
        E=np.r_[s.f[:,:2],s.f[:,1:],s.f[:,[2,0]]]; A=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); A.data[:]=1; s.A=A
        s.shift,s.knots,s.dirs=shift,knots,dirs
    def smooth(s,x,k,A=None):
        A=s.A if A is None else A; d=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
        for _ in range(k): x=.5*x+.5*(d@x)
        return x
    def big(s,sel,least):
        i=np.where(sel)[0]; k,l=cc(s.A[i][:,i],directed=False); z=np.bincount(l); r=np.zeros(s.n,bool); r[i[z[l]>=least]]=True; return r
    def pose(s,loose):
        x,y,z=s.P.T; s.Q=s.P+[0,0,s.shift]; ax=np.abs(x)
        s.arms=(ax>np.interp(y,[.7,.8,.95,1.0,1.12,1.25,1.5],[.335,.335,.31,.285,.24,.215,.205]))&(y<1.56)&(y>.7)&~loose
        yk,zk=s.knots; i=np.where(s.arms)[0]; s.Q[i,2]+=np.interp(y[i],yk,zk)
        for sd in (1,-1):
            i=np.where(s.arms&(x*sd>0))[0]; w0=np.array([.387*sd,.931,.116]); u0=np.array([.033*sd,-.095,s.dirs[0]]); u1=np.array([.030*sd,-.095,s.dirs[1]]); u0/=np.linalg.norm(u0); u1/=np.linalg.norm(u1)
            v=np.cross(u0,u1); K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); RR=np.eye(3)+K+K@K/(1+u0@u1); h=ss((.975-y[i])/.07)[:,None]; s.Q[i]=s.Q[i]*(1-h)+((s.Q[i]-w0)@RR.T+w0)*h
    def weigh(s,src,loose,part,nk):
        SV,SW=src; isarm=SW[:,armish].sum(1)>.5; n=s.n; x,y,z=s.P.T; W=np.zeros((n,NB))
        for sel,o in ((s.arms,isarm|(SV[:,1]>1.3)),(~s.arms&~loose,~isarm|(SV[:,1]>1.3))):
            i=np.where(sel)[0]; s_=np.where(o)[0]; d,j=cKDTree(SV[s_]).query(s.Q[i],k=8); w=1/(d+.006)**2; w/=w.sum(1,keepdims=True); W[i]=(SW[s_[j]]*w[:,:,None]).sum(1)
        hd=(y>nk)&~loose; W[hd]=0; W[hd,ix["head"]]=1; s.part=part+(s.arms&(y<1.2))*8
        co=s.A.tocoo(); pa=s.part; keep=(pa[co.row]==pa[co.col])|((s.P[co.row,1]>1.2)&((pa[co.row]&7)==0)&((pa[co.col]&7)==0)); A=coo_matrix((co.data[keep],(co.row[keep],co.col[keep])),(n,n)).tocsr()
        fing=(y<.87)&s.arms; s.W=np.where(fing[:,None],s.smooth(W,2,A),s.smooth(W,10,A)); up=hd&(y>nk+.06); s.W[up]=0; s.W[up,ix["head"]]=1
    def limb(s,sel,root,nb,stem,anchor,soft):
        Q=s.Q; i=np.where(sel)[0]; co=s.A[i][:,i].tocoo(); D=coo_matrix((np.linalg.norm(Q[i][co.row]-Q[i][co.col],axis=1),(co.row,co.col)),(len(i),len(i))).tocsr()
        d=np.linalg.norm(Q[i]-root,axis=1); d=dijkstra(D,indices=np.argsort(d)[:12],min_only=True); d[~np.isfinite(d)]=d[np.isfinite(d)].max(); t=d/d.max()
        pts=np.array([Q[i][np.abs(t-e)<.03].mean(0) for e in np.linspace(0,1,nb+1)]); bones[stem]=pts; print(stem,pts.round(2).tolist())
        k0,k1,f_=along(t,nb); w=np.zeros((len(i),NB)); r=np.arange(len(i)); g0=ss(t/soft)
        w[r,[ix[f"{stem}_{k}"] for k in k0]]+=(1-f_)*g0; w[r,[ix[f"{stem}_{k}"] for k in k1]]+=f_*g0; w[:,ix[anchor]]+=1-g0; s.W[i]=w
    def finish(s):
        W=s.W; o=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,o,1); w/=np.maximum(w.sum(1,keepdims=True),1e-12); w[w<.004]=0; w/=np.maximum(w.sum(1,keepdims=True),1e-9); o[w==0]=0; print('weightless',(w.sum(1)<.9).sum()); s.jo,s.we=o.astype(np.uint8),w.astype(np.float32)
        far=np.zeros(len(s.f)); 
        for a,b_ in ((0,1),(1,2),(2,0)): far=np.maximum(far,np.abs(W[s.f[:,a]]-W[s.f[:,b_]]).sum(1))
        pf=s.part[s.f]&7; mixed=(pf.min(1)!=pf.max(1)); y=s.P[s.f][:,:,1].mean(1); s.cut=((far>.9)&(pf.max(1)==0))|(mixed&(far>.45)); print("faces",len(s.f),"cut",s.cut.sum())
def along(t,nb):
    a=np.clip(t*nb-.5,0,nb-1); k=np.minimum(a.astype(int),nb-1); return k,np.minimum(k+1,nb-1),a-k

# ======== in armour
a_=Body("m.npz",-.17,([.80,.931,1.125,1.42],[.075,.075,.045,0]),(.015,.053)); x,y,z=a_.P.T; r_,g_,b_=a_.c.T; ax=np.abs(x)
red=(r_>55)&(g_<r_*.38)&(b_<r_*.45); ok=(z<np.interp(y,[.2,.3,1.1,1.3,1.5],[.13,.115,.04,.05,.07]))&(y<1.49)&(y>.2)&~((ax>.265)&(y>.95))
cape=(a_.smooth((red&ok).astype(float),4)>.5)&ok; cape=a_.big(cape,300); cape=~a_.big(~cape,400); cape&=~((z>-.035)&(ax<.23)&(y<.9)); cape=a_.big(cape,300)
tail=~cape&(ax<.2)&(y<.90)&(y>.05)&(z<np.interp(y,[.1,.3,.5,.7,.9],[.06,.05,.0,.012,.03]))&(r_>g_*1.15); tail=a_.big(tail,400)
plume=~cape&(((y>1.79)&(ax>.04)&((g_/np.maximum(r_,1)<.68)|(b_/np.maximum(r_,1)>.52)))|((y>1.812)&(ax>.035))|(y>1.885)|((z<.095)&(y>1.66)&(y<1.9)))&(y>1.6); plume=a_.big(plume,200)
loose=cape|tail|plume; a_.pose(loose); a_.weigh(source(("b_","g_")),loose,cape*1+tail*2+plume*3,1.545); Q=a_.Q
for s,sd in (("l",1),("r",-1)):
    sel=plume&(x*sd>0); i=np.where(sel)[0]; a_.limb(sel,Q[i][(Q[i][:,1]<1.845)&(a_.P[i][:,2]>.12)].mean(0),7,"plume"+s,"head",.12)
# six columns of bones over its width, seven down
ci=np.where(cape)[0]; qc=Q[ci]; top_,bot=1.36,qc[:,1].min()
hy=np.linspace(bot,top_+.1,24); half=np.array([np.percentile(np.abs(qc[np.abs(qc[:,1]-h)<.04][:,0]),99) for h in hy]); hw=lambda yy:np.interp(yy,hy,half)
cols=[.16,.53,.90]; kt=cKDTree(np.c_[qc[:,0],qc[:,1]])
for s,sd,k0_ in (("l",1,0),("r",-1,3)):
    for k,u in enumerate(cols):
        pts=[]
        for h in np.linspace(top_,bot+.01,8):
            X=sd*u*hw(h); near=kt.query([X,h],k=14)[1]; pts.append([X,h,np.median(qc[near,2])])
        pts=np.array(pts); pts[1:-1,2]=(pts[:-2,2]+2*pts[1:-1,2]+pts[2:,2])/4; bones[f"cape{k0_+k}"]=pts
print("cape",bones["cape0"].round(2).tolist(),bones["cape2"].round(2).tolist())
order=[5,4,3,0,1,2]; at=np.array([-.90,-.53,-.16,.16,.53,.90])
def under_cape(q,g0,anchor):
    """Hangs these places on the bones of the cape; g0 = how much, the rest on the anchor."""
    u=np.clip(q[:,0]/hw(q[:,1]),-.9,.9); a=np.clip(np.searchsorted(at,u,side="right")-1,0,4); fu=(u-at[a])/(at[a+1]-at[a]); t=np.clip((top_-q[:,1])/(top_-bot),0,1)
    k0,k1,f_=along(t,7); w=np.zeros((len(q),NB)); r=np.arange(len(q))
    for cc_,cw in ((a,1-fu),(a+1,fu)):
        for kk,kw in ((k0,1-f_),(k1,f_)): np.add.at(w,(r,[ix[f"cape{order[q_]}_{k}"] for q_,k in zip(cc_,kk)]),cw*kw*g0)
    w[:,ix[anchor]]+=1-g0; return w
a_.W[ci]=under_cape(qc,ss((top_+.02-qc[:,1])/.14),"spine_03")
# the tail under it goes with the cloth, a hand's breadth inside it: so it can never come through, and shows only below the hem
ti=np.where(tail)[0]; qt=a_.Q[ti]; a_.W[ti]=under_cape(qt,ss((qt[:,1].max()-.02-qt[:,1])/.30),"pelvis")
a_.cape=cape; a_.finish()
# ======== in plain cloth
d_=Body("md.npz",-.18,([.80,.931,1.01,1.125,1.42],[.066,.066,.045,.012,0]),(.027,.053)); x,y,z=d_.P.T; r_,g_,b_=d_.c.T; ax=np.abs(x)
dred=(g_<r_*.50)&(r_>70)&(y<1.53)
dtail=(ax<.24)&(y<1.02)&(y>.05)&(z<np.interp(y,[.1,.2,.75,.95,1.0],[.045,.06,.055,.045,.04]))&(r_>g_*1.2)&(r_>75)&~dred; dtail=d_.big(dtail,400); print("plain tail",dtail.sum(),d_.P[dtail].min(0).round(2),d_.P[dtail].max(0).round(2))
d_.pose(dtail); d_.weigh(source(("b_",)),dtail,dtail*2,1.52); Q=d_.Q; i=np.where(dtail)[0]; d_.limb(dtail,Q[i][Q[i][:,1]>Q[i][:,1].max()-.04].mean(0),8,"tail","pelvis",.10); d_.cape=np.zeros(d_.n,bool); d_.finish()
# ======== closing what was cut
def caps(B):
    """A flat skin over every opening the cuts left. Kept apart: (place, normal, uv, bones, weights) of loose triangles, and the part it is on."""
    keep=B.f[~B.cut]; e=np.r_[keep[:,:2],keep[:,1:],keep[:,[2,0]]]; code=lambda a,b_:np.minimum(a,b_).astype(np.int64)*B.n+np.maximum(a,b_)
    k,c_=np.unique(code(e[:,0],e[:,1]),return_counts=True); lone=e[np.isin(code(e[:,0],e[:,1]),k[c_==1])]
    a0=np.r_[B.f[:,:2],B.f[:,1:],B.f[:,[2,0]]]; k,c_=np.unique(code(a0[:,0],a0[:,1]),return_counts=True); lone=lone[~np.isin(code(lone[:,0],lone[:,1]),k[c_==1])]
    m_,l=cc(coo_matrix((np.ones(len(lone)),(lone[:,0],lone[:,1])),(B.n,B.n)).tocsr(),directed=False)
    first=np.zeros(B.n,int); first[B.inv]=np.arange(len(B.inv)); out=[]
    fn=np.cross(B.Q[B.f[:,1]]-B.Q[B.f[:,0]],B.Q[B.f[:,2]]-B.Q[B.f[:,0]]); vn=np.zeros((B.n,3))
    for q in range(3): np.add.at(vn,B.f[:,q],fn)
    for g_ in np.unique(l[lone[:,0]]):
        ed=lone[l[lone[:,0]]==g_]; v=np.unique(ed); pa=np.bincount(B.part[v]&7).argmax()
        if len(ed)<3 or pa==1 or ((B.cape[B.f].any(1))&np.isin(B.f,v).any(1)).any() and B.Q[v][:,1].mean()>1.0: continue       # what the cowl covers needs none
        cen=B.Q[v].mean(0); col=np.median(B.c[v],0); ref=first[v[np.argmin(np.linalg.norm(B.c[v]-col,axis=1))]]; nn=vn[v].sum(0); nn/=max(np.linalg.norm(nn),1e-9)
        w=B.W[v].mean(0); o=np.argsort(-w)[:4]; w=w[o]/w[o].sum(); T=len(ed)
        pos=np.stack([B.Q[ed[:,1]],B.Q[ed[:,0]],np.repeat(cen[None],T,0)],1).reshape(-1,3); jo=np.stack([B.jo[ed[:,1]],B.jo[ed[:,0]],np.repeat(o[None].astype(np.uint8),T,0)],1).reshape(-1,4); we=np.stack([B.we[ed[:,1]],B.we[ed[:,0]],np.repeat(w[None].astype(np.float32),T,0)],1).reshape(-1,4)
        un=vn/np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); out.append((pa,pos,np.stack([un[ed[:,1]],un[ed[:,0]],np.repeat(nn[None],T,0)],1).reshape(-1,3),np.repeat(B.UV[ref][None],T*3,0),jo,we)); print("cap",pa,T,cen.round(2),"wide",np.ptp(B.Q[v],0).max().round(2))
    return out
# ======== the pieces that change places
def faces(B,sel,most=2): return (sel[B.f].sum(1)>=most)&~B.cut
x,y,z=a_.P.T; r_,g_,b_=a_.c.T; ax=np.abs(x); lo=cape|tail|plume
aboot=(y<.50)&(ax>.09)&~lo&~((g_>r_*.93)&(y>.40)); aboot=a_.big(aboot,2000)
ra=g_/np.maximum(r_,1); hd=(((ax<.115)&(y>1.40)&(ra<.70)&(ra>.42)&(r_>45)&((z>.10)|(y>1.5)))|((y>1.60)&(ax<.14)))&~lo; hd=(a_.smooth(hd.astype(float),3)>.5)&~lo; hd=a_.big(hd,800); hd=~a_.big(~hd,300)&~lo
cowl=cape&(y>1.32+.09*(ax/.16)**2)
PARTS=[("a_head",a_,faces(a_,hd,1)),("a_cowl",a_,faces(a_,cowl)),("a_plume",a_,faces(a_,plume,1)),("a_body",a_,faces(a_,~lo&~aboot&~hd&(y<1.60))),("a_boot",a_,faces(a_,aboot,1)),("a_cape",a_,faces(a_,cape)&~faces(a_,cowl)),("a_tail",a_,faces(a_,tail))]
x,y,z=d_.P.T; ax=np.abs(x)
PARTS+=[("b_head",d_,faces(d_,(y>1.40)&(ax<.14)&~dred)),("b_body",d_,faces(d_,~dtail&(y>.43)&((y<1.50)|dred),1)),("b_boot",d_,faces(d_,(y<.45)&~dtail,1)),("b_tail",d_,faces(d_,dtail)),("b_knee",d_,faces(d_,(y>.42)&(y<.60)&~dtail&~dred))]
CAPS={"a":caps(a_),"b":caps(d_)}; WHERE={"a_body":0,"a_tail":2,"a_plume":3,"b_body":0,"b_tail":2}
# ---- write
for ch,pts in bones.items():
    nb=len(pts)-1
    for k in range(nb):
        i=JN[ix[f"{ch}_{k}"]]; nd=J["nodes"][i]; Y=pts[k+1]-pts[k]; Y/=np.linalg.norm(Y); old=rest[f"{ch}_{k}"][:3,:3]/np.linalg.norm(rest[f"{ch}_{k}"][:3,:3],axis=0); Xa=old[:,0]-Y*(old[:,0]@Y)
        if np.linalg.norm(Xa)<.2: Xa=old[:,2]-Y*(old[:,2]@Y)
        Xa/=np.linalg.norm(Xa); M=np.eye(4); M[:3,:3]=np.c_[Xa,Y,np.cross(Xa,Y)]; M[:3,3]=pts[k]
        L=np.linalg.inv(world(par[i]))@M; r_=L[:3,:3]; nd.pop("scale",None); nd["translation"]=L[:3,3].tolist()
        nd["rotation"]=Rotation.from_matrix(r_).as_quat().tolist()
inv_=np.array([np.linalg.inv(world(i)).T for i in JN],np.float32)          # glTF keeps them by columns
old_ib=b.acc(J["skins"][0]["inverseBindMatrices"]); chk=[k for k in range(NB) if not name[k].startswith(LOOSE)]; print("bind differs by",np.abs(old_ib.reshape(-1,4,4)[chk]-inv_[chk]).max())
loose={JN[ix[k]] for k in name if k.startswith(LOOSE)}
blob=bytearray(); acc=[]; views=[]
def add(arr,kind,ct,target=None,mm=False):
    while len(blob)%4: blob.append(0)
    v={"buffer":0,"byteOffset":len(blob),"byteLength":arr.nbytes}; 
    if target: v["target"]=target
    blob.extend(arr.tobytes()); views.append(v); a={"bufferView":len(views)-1,"componentType":ct,"count":len(arr),"type":kind}
    if mm: a["min"],a["max"]=arr.min(0).tolist(),arr.max(0).tolist()
    acc.append(a); return len(acc)-1
memo={}
def carry(i):
    if i not in memo:
        a=J["accessors"][i]; r_=b.acc(i); memo[i]=add(r_,a["type"],a["componentType"],None,"min" in a)
    return memo[i]
for an in J["animations"]:
    ch=[q_ for q_ in an["channels"] if q_["target"]["node"] not in loose]; used=sorted({q_["sampler"] for q_ in ch}); mp={o:i for i,o in enumerate(used)}
    an["samplers"]=[{**an["samplers"][o],"input":carry(an["samplers"][o]["input"]),"output":carry(an["samplers"][o]["output"])} for o in used]
    an["channels"]=[{**q_,"sampler":mp[q_["sampler"]]} for q_ in ch]
J["skins"][0]["inverseBindMatrices"]=add(inv_,"MAT4",5126)
st=next(i for i,q_ in enumerate(J["nodes"]) if q_["name"]=="staff"); ms=J["meshes"][J["nodes"][st]["mesh"]]
for p_ in ms["primitives"]: p_["attributes"]={k:carry(v) for k,v in p_["attributes"].items()}; p_["indices"]=carry(p_["indices"])
dead=[i for i,q_ in enumerate(J["nodes"]) if "mesh" in q_ and i!=st]
meshes=[ms]; J["nodes"][st]["mesh"]=0
mats=J["materials"]; mi={m_["name"]:i for i,m_ in enumerate(mats)}; mats.append({"name":"x_plain"}); mi["x_plain"]=len(mats)-1
for nm,B,sel in PARTS:
    ff=B.F[sel]; u_,ff=np.unique(ff,return_inverse=True); ff=ff.reshape(-1,3).astype(np.uint32); iv=B.inv[u_]; nn_=B.N[u_]/np.maximum(np.linalg.norm(B.N[u_],axis=1,keepdims=True),1e-9)
    A=[B.Q[iv],nn_,B.UV[u_],B.jo[iv],B.we[iv]]
    for cp in CAPS[nm[0]] if nm in WHERE else []:
        if cp[0]==WHERE[nm]: ff=np.r_[ff,np.arange(len(cp[1])).reshape(-1,3).astype(np.uint32)+len(A[0])]; A=[np.concatenate(q_) for q_ in zip(A,cp[1:])]
    pr={"attributes":{"POSITION":add(A[0].astype(np.float32),"VEC3",5126,34962,True),"NORMAL":add(A[1].astype(np.float32),"VEC3",5126,34962),"TEXCOORD_0":add(A[2].astype(np.float32),"VEC2",5126,34962),"JOINTS_0":add(A[3].astype(np.uint8),"VEC4",5121,34962),"WEIGHTS_0":add(A[4].astype(np.float32),"VEC4",5126,34962)},"indices":add(ff.ravel(),"SCALAR",5125,34963),"material":mi["x_hero" if B is a_ else "x_plain"]}
    meshes.append({"name":nm,"primitives":[pr]}); i=dead.pop(0); J["nodes"][i]={"mesh":len(meshes)-1,"name":nm,"skin":0}; print(nm,len(ff),"tris",B.Q[iv].min(0).round(2),B.Q[iv].max(0).round(2))
gone=set(dead); nm_=[i for i in range(len(J["nodes"])) if i not in gone]; mp={o:i for i,o in enumerate(nm_)}
for q_ in J["nodes"]:
    if "children" in q_: q_["children"]=[mp[k] for k in q_["children"] if k in mp]
J["nodes"]=[J["nodes"][i] for i in nm_]; J["scenes"][0]["nodes"]=[mp[k] for k in J["scenes"][0]["nodes"] if k in mp]; J["skins"][0]["joints"]=[mp[k] for k in JN]
if "skeleton" in J["skins"][0]: J["skins"][0]["skeleton"]=mp[J["skins"][0]["skeleton"]]
for an in J["animations"]:
    for q_ in an["channels"]: q_["target"]["node"]=mp[q_["target"]["node"]]
for m_ in mats: 
    for k in list(m_):
        if k!="name": m_.pop(k)
for k in ("textures","images","samplers","extensionsUsed","extensionsRequired"): J.pop(k,None)
J["meshes"],J["accessors"],J["bufferViews"]=meshes,acc,views
while len(blob)%4: blob.append(0)
J["buffers"]=[{"byteLength":len(blob)}]; js=json.dumps(J,separators=(",",":")).encode(); js+=b" "*(-len(js)%4)
import os; os.makedirs(OUT,exist_ok=True)
open(OUT+"hero.glb","wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+bytes(blob)); print("wrote",len(blob)//1000,"kB")

# ======== the pictures: roughness in red, metal in green. Skin, hair, cloth and feathers are no metal, whatever the picture says
from PIL import Image,ImageDraw,ImageFilter
def packed(src,dst,B,soft):
    q=np.asarray(Image.open(src).convert("RGB")); S=q.shape[0]; o=np.zeros_like(q); o[...,0]=q[...,1]
    if soft is not None:
        m_=Image.new("L",(S,S),0); d=ImageDraw.Draw(m_)
        for t in (B.UV[B.F[soft]]*S): d.polygon([tuple(p_) for p_ in t],fill=255,outline=255)
        m_=np.asarray(m_.filter(ImageFilter.MaxFilter(5))); g_=Image.fromarray(q[...,2]).filter(ImageFilter.MedianFilter(5)); g_=np.asarray(g_).astype(float)/255; g_=ss((g_-.2)/.45)*.95; g_[m_>0]=0; o[...,1]=(g_*255).astype(np.uint8)
    Image.fromarray(o).save(dst)
if "pictures" in sys.argv:
    packed("tex_rm.jpg",OUT+"hero_rmg.png",a_,(cape|tail|plume|hd)[a_.f].sum(1)>=2); packed("dtex_rm.jpg",OUT+"plain_rmg.png",d_,None)
