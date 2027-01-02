"""The moves with which he gets out of the way: there is no block in this game. moves.py IN.glb OUT.glb adds roll, rollback, dive, slipl, slipr.
Every frame is set on the ground by his lowest point, staff included."""
import sys,json,struct
SRC,DST=sys.argv[1:3]
src=open(__file__.replace("moves.py","hold.py")).read().split("if __name__")[0].replace('sys.argv=["x"]','pass').replace('"C:/Work/GAME/prototype3d/assets/hero3/hero.glb"','SRC')
exec(src)
ss=lambda t:(lambda k:k*k*(3-2*k))(np.clip(t,0,1)); unit=lambda v:v/np.linalg.norm(v)
jn=[N[i]["name"] for i in J["skins"][0]["joints"]]; IB=b.acc(J["skins"][0]["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1).astype(float)
ms=[]
for k,step in (("b_body",6),("b_boot",5),("b_head",8),("staff",4),("a_head",6)):
    p=J["meshes"][N[nm[k]]["mesh"]]["primitives"][0]["attributes"]; ms.append([b.acc(p[q])[::step].astype(t) for q,t in (("POSITION",float),("JOINTS_0",int),("WEIGHTS_0",float))])
V=np.concatenate([m[0] for m in ms]); V=np.c_[V,np.ones(len(V))]; Jn=np.concatenate([m[1] for m in ms]); Ww=np.concatenate([m[2] for m in ms])
def world(P):
    W={}
    def w(i):
        if i not in W: W[i]=(w(par[i]) if i in par else np.eye(4))@M(*P[i])
        return W[i]
    for i in range(len(N)): w(i)
    return W
def points(P):
    W=world(P); S=np.array([W[i] for i in J["skins"][0]["joints"]])@IB; return np.einsum("nk,nkij,nj->ni",Ww,S[Jn],V)[:,:3]
copy=lambda P:{i:list(v) for i,v in P.items()}
def turn(P,bone,axis,deg):
    """turns a bone about an axis of his own body: x to his left, y up, z ahead"""
    W=world(P); i=nm[bone]; R=Ro.from_rotvec(np.radians(deg)*np.array(axis,float)).as_matrix(); up=W[par[i]][:3,:3]; P[i][1]=Ro.from_matrix(up.T@R@W[i][:3,:3]).as_quat()
def aim(a,b_): a,b_=unit(a),unit(b_); v=np.cross(a,b_); c=a@b_; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c) if c>-.9999 else np.eye(3)
def reach(P,s,wrist,hand,out):
    """puts a hand at a place, turned as given; the elbow goes outwards"""
    W=world(P); A,B,C=(W[nm[q+s]] for q in("upperarm","lowerarm","hand")); pa,pb,pc=A[:3,3],B[:3,3],C[:3,3]; l1,l2=np.linalg.norm(pb-pa),np.linalg.norm(pc-pb); d=wrist-pa; r=np.clip(np.linalg.norm(d),abs(l1-l2)+.02,(l1+l2)*.99); d=unit(d); be=unit(np.array(out,float)-d*(np.array(out,float)@d)); x=(l1*l1-l2*l2+r*r)/(2*r); el=pa+d*x+be*np.sqrt(max(0,l1*l1-x*x))
    Ra=aim(pb-pa,el-pa)@A[:3,:3]; k=Ra@A[:3,:3].T; Rb=aim(k@(pc-pb),pa+d*r-el)@k@B[:3,:3]; up=W[par[nm["upperarm"+s]]][:3,:3]; q=lambda m:Ro.from_matrix(m).as_quat(); P[nm["upperarm"+s]][1]=q(up.T@Ra); P[nm["lowerarm"+s]][1]=q(Ra.T@Rb); P[nm["hand"+s]][1]=q(Rb.T@hand)
def mix(A,B,k):
    O={}
    for i in A:
        a,c=A[i],B[i]; r=(Ro.from_quat(a[1]).inv()*Ro.from_quat(c[1])).as_rotvec(); O[i]=[a[0]*(1-k)+c[0]*k,(Ro.from_quat(a[1])*Ro.from_rotvec(r*k)).as_quat(),a[2]]
    return O
clip={a["name"]:a for a in J["animations"]}
idle,_=pose(clip["idle"],0); low,_=pose(clip["crouch"],0); sweep,_=pose(clip["slam"],9)          # slam: both hands closed round the staff
# ---- curled up: knees to the chest, chin down, the staff across his shins in both fists
ball=copy(idle)
for q,a in (("spine_01",26),("spine_02",24),("spine_03",20),("neck_01",24),("head",22)): turn(ball,q,(1,0,0),a)
for s,sd in (("_l",1),("_r",-1)):
    W=world(ball); v=(W[nm["calf"+s]]-W[nm["thigh"+s]])[:3,3]; W0=W
    R=aim(v,(.10*sd,.18,.98)); i=nm["thigh"+s]; ball[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@R@W[i][:3,:3]).as_quat()
    W=world(ball); i=nm["calf"+s]; v=(W[nm["foot"+s]]-W[i])[:3,3]; R=aim(v,(-.03*sd,-.80,-.60)); ball[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@R@W[i][:3,:3]).as_quat()
    W=world(ball); i=nm["foot"+s]; v=(W[nm["ball"+s]]-W[i])[:3,3]; R=aim(v,(.1*sd,-.75,.65)); ball[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@R@W[i][:3,:3]).as_quat()
W=world(ball); shin=(W[nm["calf_l"]]+W[nm["calf_r"]]+W[nm["foot_l"]]+W[nm["foot_r"]])[:3,3]/4; across=shin+np.array([0,.03,.13])
for bn in nm:
    if bn[-2:]=="_l" and bn.split("_")[0] in("index","middle","ring","pinky","thumb"): ball[nm[bn]][1]=sweep[nm[bn]][1]
W=world(sweep); pol=W[nm["pole"]]
for s,sd in (("_r",-1),("_l",1)):
    h=W[nm["hand"+s]]; rel=np.linalg.inv(pol)@h; best=None                       # the grip as it is in the two-handed blow, the staff laid across
    for sg in (1,-1):
        for fi in np.radians(np.arange(-180,180,10)):
            T=np.eye(4); T[:3,:3]=aim((0,1,0),(sg,0,0)); T[:3,:3]=Ro.from_rotvec([fi,0,0]).as_matrix()@T[:3,:3]; r=T[:3,:3]@rel[:3,:3]; r=r@np.diag(1/np.linalg.norm(r,axis=0)); off=T[:3,:3]@(rel[:3,3]-np.array([0,rel[1,3],0])); w_=across+[sd*.20,0,0]+off
            fo=unit(w_-world(ball)[nm["upperarm"+s]][:3,3]); e=-(unit(r[:,1])@fo)-.4*unit(r[:,1])[2]*0
            if best is None or e<best[0]: best=(e,w_,r,sg)
    print("fist",s,"lies with the arm",round(-best[0],2),"staff to",best[3]); reach(ball,s,best[1],best[2],(sd*1.,-.1,.25))
W=world(ball); print("staff in the curl",unit(W[nm["pole"]][:3,1]).round(2),"size",np.ptp(points(ball),0).round(2))
# ---- stretched out in the air
far=copy(ball)
for q,a in (("spine_01",-20),("spine_02",-20),("spine_03",-16),("neck_01",-26),("head",-30)): turn(far,q,(1,0,0),a)
for s,sd in (("_l",1),("_r",-1)):
    for bn,to in (("thigh",(.10*sd,-.97,.2 if sd>0 else -.05)),("calf",(.05*sd,-.9,-.42 if sd>0 else -.2))):
        W=world(far); i=nm[bn+s]; v=(W[nm[("calf" if bn=="thigh" else "foot")+s]]-W[i])[:3,3]; far[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@aim(v,to)@W[i][:3,:3]).as_quat()
# ---- slipping aside: low, one leg far out, leaning from the blow
def slip(sd):
    P=mix(idle,low,.55); lead,trail=("_l","_r") if sd>0 else ("_r","_l")
    turn(P,"pelvis",(0,0,1),-16*sd); turn(P,"spine_01",(0,0,1),-8*sd); turn(P,"spine_03",(0,0,1),-10*sd); turn(P,"head",(0,0,1),22*sd)
    for s,x,z in ((lead,.62*sd,.30),(trail,-.55*sd,-.15)):
        W=world(P); i=nm["thigh"+s]; v=(W[nm["calf"+s]]-W[i])[:3,3]; P[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@aim(v,(x,-.78,z))@W[i][:3,:3]).as_quat()
        W=world(P); i=nm["calf"+s]; v=(W[nm["foot"+s]]-W[i])[:3,3]; P[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@aim(v,(x*.35 if s==lead else x*1.1,-.9,-.3))@W[i][:3,:3]).as_quat()
        W=world(P); i=nm["foot"+s]; v=(W[nm["ball"+s]]-W[i])[:3,3]; P[i][1]=Ro.from_matrix(W[par[i]][:3,:3].T@aim(v,(.15*(1 if s=="_l" else -1),-.55,.82))@W[i][:3,:3]).as_quat()
    return P
root=nm["pelvis"]
def frame(P,deg,rise=0.):
    """turned over by so many degrees round his own middle, and set on the ground"""
    P=copy(P); q=points(P); c=(q.min(0)+q.max(0))/2; c[0]=0; R=Ro.from_euler("x",deg,degrees=True).as_matrix(); W=world(P); up=W[par[root]]; G=W[root].copy(); G[:3,:3]=R@G[:3,:3]; G[:3,3]=R@(G[:3,3]-c)+c; T=np.eye(4); T[:3,:3]=R; T[:3,3]=c-R@c
    y=((q-c)@R.T+c)[:,1].min(); G[1,3]+=-y+.005+rise; L=np.linalg.inv(up)@G; P[root][0]=L[:3,3]; P[root][1]=Ro.from_matrix(L[:3,:3]/np.linalg.norm(L[:3,:3],axis=0)).as_quat(); return P
blob=bytearray(b.b); views,acc=J["bufferViews"],J["accessors"]
def add(arr,kind):
    arr=np.asarray(arr,np.float32)
    while len(blob)%4: blob.append(0)
    views.append({"buffer":0,"byteOffset":len(blob),"byteLength":arr.nbytes}); blob.extend(arr.tobytes()); a={"bufferView":len(views)-1,"componentType":5126,"count":len(arr),"type":kind}
    if kind=="SCALAR": a["min"],a["max"]=[float(arr.min())],[float(arr.max())]
    acc.append(a); return len(acc)-1
loose=("cape","plume","tail")
def write(name,F):
    n=len(F); t=add(np.arange(n)/30,"SCALAR"); S,C=[],[]
    for i in range(len(N)):
        if N[i].get("name","").startswith(loose) or i not in {c["target"]["node"] for c in clip["idle"]["channels"]}: continue
        for k,path,kind in ((0,"translation","VEC3"),(1,"rotation","VEC4")):
            v=np.array([f[i][k] for f in F])
            if k: 
                for z in range(1,n):
                    if v[z]@v[z-1]<0: v[z]*=-1
            S.append({"input":t,"output":add(v,kind),"interpolation":"LINEAR"}); C.append({"sampler":len(S)-1,"target":{"node":i,"path":path}})
    J["animations"]=[a for a in J["animations"] if a["name"]!=name]+[{"name":name,"samplers":S,"channels":C}]; print(name,n,"frames")
def roll(n,sg):
    F=[]
    for f in range(n):
        t=f/(n-1); k=ss(t/.24)*ss((1-t)/.26); a=360*ss((t-.03)/.90)**.96; F.append(frame(mix(idle,ball,k),sg*a))
    return F
write("roll",roll(19,1)); write("rollback",roll(20,-1))
F=[]; n=26
for f in range(n):
    t=f/(n-1); up=ss(t/.16)*(1-ss((t-.30)/.16)); k=ss((t-.24)/.14)*ss((1-t)/.20); P=mix(mix(idle,far,ss(t/.12)*(1-ss((t-.8)/.2))),ball,k); a=84*ss(t/.24)+276*ss((t-.26)/.66); F.append(frame(P,a,.42*up))
write("dive",F)
for nme,sd in (("slipl",1),("slipr",-1)):
    S_=slip(sd); F=[]; n=14
    for f in range(n): t=f/(n-1); F.append(frame(mix(idle,S_,ss(t/.26)*ss((1-t)/.42)),0,.05*np.sin(np.pi*np.clip(t/.55,0,1))))
    write(nme,F)
while len(blob)%4: blob.append(0)
J["buffers"]=[{"byteLength":len(blob)}]; js=json.dumps(J,separators=(",",":")).encode(); js+=b" "*(-len(js)%4)
open(DST,"wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+bytes(blob)); print("wrote",DST)
