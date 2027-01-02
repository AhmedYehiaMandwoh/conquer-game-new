"""His hands close round the staff. grip.py IN.glb OUT.glb : puts in the staff of Ahmed's file (wand.py) and holds it in the right hand just as the
figure in that file does (fit.py -> grip.json); the staff goes where it went in every move, the wrist gives way. The left hand is brought to it
wherever a move is made with two hands."""
import sys,json,struct
import numpy as np
from scipy.spatial.transform import Rotation as Ro
from scipy.optimize import minimize
from g import G
SRC,DST=sys.argv[1:3]
FAT=.0095; RAD=.0215            # half a finger; the staff where a hand holds it
b=G(SRC); J=b.j; N=J["nodes"]; nm={n["name"]:i for i,n in enumerate(N)}; par={k:i for i,q in enumerate(N) for k in q.get("children",[])}
ss=lambda t:(lambda k:k*k*(3-2*k))(np.clip(t,0,1)); unit=lambda v:v/np.linalg.norm(v)
base=[[np.array(n.get("translation",[0,0,0]),float),np.array(n.get("rotation",[0,0,0,1]),float),np.array(n.get("scale",[1,1,1]),float)] for n in N]
def mat(t,r,s=1): m=np.eye(4); m[:3,:3]=Ro.from_quat(r).as_matrix()*s; m[:3,3]=t; return m
def world(P):
    W={}
    def w(i):
        if i not in W: W[i]=(w(par[i]) if i in par else np.eye(4))@mat(*P[i])
        return W[i]
    for i in range(len(N)): w(i)
    return W
def sample(a):
    """every frame of a move, as local poses"""
    T=max(b.acc(s["input"]).max() for s in a["samplers"]); n=int(round(T*30))+1; out=[[list(v) for v in base] for _ in range(n)]
    for c in a["channels"]:
        s=a["samplers"][c["sampler"]]; o=b.acc(s["output"]).astype(float); t=b.acc(s["input"]).ravel(); q={"translation":0,"rotation":1,"scale":2}[c["target"]["path"]]
        for f in range(n):
            k=int(np.clip(np.searchsorted(t,f/30+1e-4)-1,0,len(t)-1)); k2=min(k+1,len(t)-1); u=0 if k2==k or s.get("interpolation")=="STEP" else np.clip((f/30-t[k])/(t[k2]-t[k]),0,1); v,v2=o[k],o[k2]
            if q==1 and v@v2<0: v2=-v2
            v=v*(1-u)+v2*u; out[f][c["target"]["node"]][q]=v/np.linalg.norm(v) if q==1 else v
    return out
R0=world(base); skin=J["skins"][0]; jn=[N[i]["name"] for i in skin["joints"]]
# ---- the staff, in the pole's own measure
blob=bytearray(b.bin if hasattr(b,"bin") else b.b)
views,acc=J["bufferViews"],J["accessors"]
def add(arr,kind,ct=5126,target=None):
    arr=np.asarray(arr,{5126:np.float32,5125:np.uint32,5121:np.uint8}[ct])
    while len(blob)%4: blob.append(0)
    views.append({"buffer":0,"byteOffset":len(blob),"byteLength":arr.nbytes}); blob.extend(arr.tobytes()); a={"bufferView":len(views)-1,"componentType":ct,"count":len(arr),"type":kind}
    if target: views[-1]["target"]=target
    if kind=="SCALAR" and ct==5126: a["min"],a["max"]=[float(arr.min())],[float(arr.max())]
    if kind=="VEC3" and target: a["min"],a["max"]=arr.min(0).tolist(),arr.max(0).tolist()
    acc.append(a); return len(acc)-1
pole0=R0[nm["pole"]]; z=np.load("wand.npz"); q0=pole0[:3,:3]/np.linalg.norm(pole0[:3,:3],axis=0); n_=len(z["pos"]); jo=np.zeros((n_,4)); jo[:,0]=[N[i]["name"] for i in J["skins"][0]["joints"]].index("pole"); we=np.zeros((n_,4)); we[:,0]=1
p_=J["meshes"][N[nm["staff"]]["mesh"]]["primitives"][0]; p_["attributes"]={"POSITION":add((np.c_[z["pos"],np.ones(n_)]@pole0.T)[:,:3],"VEC3",5126,34962),"NORMAL":add(z["nrm"]@q0.T,"VEC3",5126,34962),"TEXCOORD_0":add(z["uv"],"VEC2",5126,34962),"JOINTS_0":add(jo,"VEC4",5121,34962),"WEIGHTS_0":add(we,"VEC4",5126,34962)}; p_["indices"]=add(z["fc"].ravel(),"SCALAR",5125,34963)
# ---- one hand round it
FING=["index","middle","ring","pinky"]
def hand(s):
    """Where the staff lies in this hand, and how each finger is bent. Everything in the hand's own measure."""
    H=np.linalg.inv(R0[nm["hand_"+s]]); at=lambda q:(H@R0[nm[q]])[:3,3]
    # the flesh of this hand
    fl=[]
    for m_ in ("b_body","a_body"):
        p=J["meshes"][N[nm[m_]]["mesh"]]["primitives"][0]["attributes"]; x=b.acc(p["POSITION"]).astype(float); j=b.acc(p["JOINTS_0"]).astype(int); w=b.acc(p["WEIGHTS_0"]); k=(w*(j==jn.index("hand_"+s))).sum(1)>.6; fl.append((np.c_[x[k],np.ones(k.sum())]@H.T)[:,:3])
    line=unit(at("index_01_"+s)-at("pinky_01_"+s)); mid=(at("index_01_"+s)+at("pinky_01_"+s)+at("middle_01_"+s)+at("ring_01_"+s))/4
    f2=at("middle_02_"+s)-at("middle_01_"+s); ax=(H@R0[nm["middle_01_"+s]])[:3,0]; ax/=np.linalg.norm(ax); curl=unit(np.cross(ax,f2)); palm=unit(curl-line*(curl@line)); fore=unit(np.cross(line,palm)); fore*=np.sign(fore@f2)
    c0=mid-fore*.016; deep=[]
    for x in fl:
        d=x-c0; k=(abs(d@line)<.03)&(abs(d@fore)<.02); deep.append(np.percentile(d[k]@palm,97))
    c=c0+palm*(deep[0]+RAD-.003); print("hand",s,"palm",np.round(palm,2),"skin lies",np.round(deep,4),"staff at",c.round(3))
    dist=lambda p:np.linalg.norm((p-c)-line*((p-c)@line)); R=RAD+FAT; bend={}
    for f in FING:                                              # each finger bends until it lies on the staff along its whole length
        ids=[nm[f"{f}_{k}_{s}"] for k in ("01","02","03")]; T0=H@R0[par[ids[0]]]; tip=base[ids[2]][0]*.9
        def line_(g_):
            T=T0; q=[]
            for z in range(3): T=T@mat(base[ids[z]][0],(Ro.from_quat(base[ids[z]][1])*Ro.from_rotvec([g_[z],0,0])).as_quat()); q.append(T[:3,3])
            return q+[(T@np.r_[tip,1])[:3]]
        def cost_(g_):
            q=line_(g_); e=0
            for u_,w_ in ((q[1],.7),((q[1]+q[2])/2,1),(q[2],1),((q[2]+q[3])/2,1),(q[3],1.5)): d=(dist(u_)-R)*100; e+=w_*d*d*(5 if d<0 else 1)
            return e+.10*((g_-np.radians([60,55,35]))**2).sum()+5*np.maximum(0,np.radians(5)-g_).sum()+5*np.maximum(0,g_-np.radians([95,105,75])).sum()
        o=minimize(cost_,np.radians([60,55,35]),method="Powell",bounds=np.radians([[10,92],[10,100],[5,70]]),options={"xtol":1e-4})
        for z,k in enumerate(("01","02","03")): bend[f"{f}_{k}"]=(Ro.from_quat(base[ids[z]][1])*Ro.from_rotvec([o.x[z],0,0])).as_quat()
        print(f,np.degrees(o.x).round(),[round(dist(q)-RAD,4) for q in line_(o.x)],end="; ")
    print()
    ids=[nm[f"thumb_{k}_{s}"] for k in ("01","02","03")]; T0=H@R0[par[ids[0]]]; tip=base[ids[2]][0]*.9; far=unit(palm+fore*.35)
    def th(x):
        T=T0; pts=[]
        for q in range(3): T=T@mat(base[ids[q]][0],(Ro.from_quat(base[ids[q]][1])*Ro.from_rotvec(x[q*3:q*3+3])).as_quat()); pts.append(T[:3,3])
        pts.append((T@np.r_[tip,1])[:3]); return pts
    def cost(x):
        p=th(x); e=0
        for a_,w_ in ((p[2],1),(p[3],2),((p[1]+p[2])/2,.5),((p[2]+p[3])/2,1)): d=dist(a_)-(RAD+FAT*1.15); e+=w_*(d*100)**2*(4 if d<0 else 1)
        rim=(p[3]-c)-line*((p[3]-c)@line); e+=3*(1-unit(rim)@far); al=(p[3]-c)@line; e+=(max(0,abs(al-.028)-.012)*100)**2*.3
        return e+.25*(x[:3]**2).sum()+.6*(x[3:]**2).sum()+2*(x[[4,7]]**2).sum()
    o=min((minimize(cost,x0,method="Powell",options={"maxiter":6000,"xtol":1e-4}) for x0 in (np.zeros(9),np.r_[np.radians([30,0,0]),np.radians([20,0,0]),np.radians([30,0,0])],np.r_[np.radians([0,0,30]),np.zeros(6)],np.r_[np.radians([0,40,0]),np.zeros(6)])),key=lambda o:o.fun)
    for q,k in enumerate(("01","02","03")): bend["thumb_"+k]=(Ro.from_quat(base[ids[q]][1])*Ro.from_rotvec(o.x[q*3:q*3+3])).as_quat()
    p=th(o.x); print("thumb cost",round(o.fun,2),"off the staff",[round(dist(q)-RAD,4) for q in p],"turns",np.degrees(o.x).round())
    return {"c":c,"line":line,"bend":bend}
HL=hand("l"); gj=json.load(open("grip.json")); HR={"c":np.array(gj["c"]),"line":-unit(np.array(gj["line"])),"bend":{k:np.array(v) for k,v in gj["bend"].items()}}
# ---- the staff in the right hand, the same in every move: its length along the knuckles, turned as little as can be
P0=sample(J["animations"][0])[0]; pl=P0[nm["pole"]]; was=mat(*pl); d=unit(was[:3,1]); l=HR["line"]*np.sign(HR["line"]@d); v_=np.cross(d,l); K=np.array([[0,-v_[2],v_[1]],[v_[2],0,-v_[0]],[-v_[1],v_[0],0]]); turn=np.eye(3)+K+K@K/(1+d@l)
rot=turn@Ro.from_quat(pl[1]).as_matrix(); org=HR["c"]+l*((was[:3,3]-HR["c"])@l); print("staff moves in the hand by",np.round(org-was[:3,3],3),"turns",np.degrees(np.arccos(min(1,d@l))).round(1))
POLE=(org,Ro.from_matrix(rot).as_quat())
# ---- writing
def aim(a,b_): a,b_=unit(a),unit(b_); v=np.cross(a,b_); c=a@b_; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c) if c>-.9999 else np.eye(3)
OLD=(was[:3,3],unit(was[:3,1]))
REST={"attack1":.4,"attack2":.4,"attack3":.4,"slam":.5,"raise":.4,"idle":.3,"walk":0,"run":0,"jump":0,"crouch":0,"sneak":0}        # where the wrist need not give way: the staff leans as the fist has it
def yields(P,k=1):
    """right wrist turned so that the staff points and lies where it did"""
    W=world(P); H=W[nm["hand_r"]]; d_=unit(H[:3,:3]@OLD[1]); at_=(H@np.r_[HR["c"]*0+OLD[0]+OLD[1]*((HR["c"]-OLD[0])@OLD[1]),1])[:3]; lh=H[:3,:3]@HR["line"]; Rm=aim(lh,lh*(1-k)+d_*k)@H[:3,:3]; goal=(at_-Rm@HR["c"])*k+H[:3,3]*(1-k)
    A,B=W[nm["upperarm_r"]],W[nm["lowerarm_r"]]; pa,pb,pc=A[:3,3],B[:3,3],H[:3,3]; l1,l2=np.linalg.norm(pb-pa),np.linalg.norm(pc-pb); d=goal-pa; r=np.clip(np.linalg.norm(d),abs(l1-l2)+.02,(l1+l2)*.998); d=unit(d); ol=unit(pc-pa); be=(pb-pa)-ol*((pb-pa)@ol); be=aim(ol,d)@be; be=unit(be-d*(be@d)); x=(l1*l1-l2*l2+r*r)/(2*r); el=pa+d*x+be*np.sqrt(max(0,l1*l1-x*x))
    Ra=aim(pb-pa,el-pa)@A[:3,:3]; loB=Ra@A[:3,:3].T@B[:3,:3]; Rb=aim(Ra@A[:3,:3].T@(pc-pb),pa+d*r-el)@loB; up=W[par[nm["upperarm_r"]]][:3,:3]; q3=lambda m_:Ro.from_matrix(m_).as_quat()
    w0=np.degrees(np.arccos(np.clip(unit(pc-pb)@unit(H[:3,1]),-1,1))); w1=np.degrees(np.arccos(np.clip(unit(pa+d*r-el)@unit(Rm[:,1]),-1,1)))
    P[nm["upperarm_r"]][1],P[nm["lowerarm_r"]][1],P[nm["hand_r"]][1]=q3(up.T@Ra),q3(Ra.T@Rb),q3(Rb.T@Rm); return w0,w1,np.linalg.norm(pa+d*r-goal)
def smooth(q):
    q=np.array(q)
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]*=-1
    return q
two={"jab","sweep","slam"}
for a in J["animations"]:
    F=sample(a); n=len(F); new={}; bw=np.array([yields(P,REST.get(a["name"],1)) for P in F]); print(a["name"],"wrist bent before",bw[:,0].mean().round(),bw[:,0].max().round(),"now",bw[:,1].mean().round(),bw[:,1].max().round(),"short by",bw[:,2].max().round(3))
    def keep(bone,path,val): new[(nm[bone],path)]=val
    for k in ("upperarm_r","lowerarm_r","hand_r"): keep(k,"rotation",smooth([P[nm[k]][1] for P in F]))
    keep("pole","translation",[POLE[0]]*n); keep("pole","rotation",[POLE[1]]*n)
    for k,q in HR["bend"].items(): keep(k+"_r","rotation",[q]*n)
    if a["name"] in two:
        tr={k:[] for k in ["upperarm_l","lowerarm_l","hand_l"]+[q+"_l" for q in HL["bend"]]}; last=None; off=[]
        for f in range(n):
            P=F[f]; P[nm["pole"]][0],P[nm["pole"]][1]=POLE; W=world(P); po=W[nm["pole"]]; ya=unit(po[:3,1]); hl=W[nm["hand_l"]]; cen=(hl@np.r_[HL["c"],1])[:3]; rel=cen-po[:3,3]; al=rel@ya; gap=np.linalg.norm(rel-ya*al); off.append(gap); k=ss((.36-gap)/.14)
            al=np.sign(al)*max(abs(al),.13) if al else .13                         # never on top of the other fist
            on=po[:3,3]+ya*al; best=None
            for sg in (1,-1):
                turned=aim(hl[:3,:3]@HL["line"],ya*sg)@hl[:3,:3]
                for fi in np.radians(np.arange(-180,180,5)):
                    Rm=Ro.from_rotvec(ya*fi).as_matrix()@turned; wr=on-Rm@HL["c"]; ref=hl[:3,:3] if last is None else last; e=Ro.from_matrix(Rm@hl[:3,:3].T).magnitude()+np.linalg.norm(wr-hl[:3,3])*4+(0 if last is None else Ro.from_matrix(Rm@last.T).magnitude()*.7)
                    fo=W[nm["lowerarm_l"]][:3,3]; e+=1.2*max(0,.35-unit(wr-fo)@unit(Rm[:,1]))*2      # the wrist does not fold back
                    if best is None or e<best[0]: best=(e,Rm,wr)
            last=best[1]; Rg=Ro.from_matrix(hl[:3,:3]); dq=(Ro.from_matrix(best[1])*Rg.inv()).as_rotvec(); Rm=(Ro.from_rotvec(dq*k)*Rg).as_matrix(); goal=hl[:3,3]*(1-k)+best[2]*k
            A,B=W[nm["upperarm_l"]],W[nm["lowerarm_l"]]; pa,pb,pc=A[:3,3],B[:3,3],hl[:3,3]; l1,l2=np.linalg.norm(pb-pa),np.linalg.norm(pc-pb); d=goal-pa; r=np.clip(np.linalg.norm(d),abs(l1-l2)+.02,(l1+l2)*.998); d=unit(d); ol=unit(pc-pa); be=(pb-pa)-ol*((pb-pa)@ol); be=unit(aim(ol,d)@be) if np.linalg.norm(be)>1e-4 else unit(np.cross(d,[0,0,1])); be=unit(be-d*(be@d)); x=(l1*l1-l2*l2+r*r)/(2*r); el=pa+d*x+be*np.sqrt(max(0,l1*l1-x*x))
            Ra=aim(pb-pa,el-pa)@A[:3,:3]; loB=Ra@A[:3,:3].T@B[:3,:3]; Rb=aim(Ra@A[:3,:3].T@(pc-pb),pa+d*r-el)@loB
            up=W[par[nm["upperarm_l"]]][:3,:3]; q3=lambda m_:Ro.from_matrix(m_).as_quat()
            tr["upperarm_l"].append(q3(up.T@Ra)); tr["lowerarm_l"].append(q3(Ra.T@Rb)); tr["hand_l"].append(q3(Rb.T@Rm))
            for q,z in HL["bend"].items():
                cur=Ro.from_quat(P[nm[q+"_l"]][1]); tr[q+"_l"].append((cur*Ro.from_rotvec((cur.inv()*Ro.from_quat(z)).as_rotvec()*k)).as_quat())
        for k_,q in tr.items():
            q=np.array(q)
            for i in range(1,n):
                if q[i]@q[i-1]<0: q[i]*=-1
            keep(k_,"rotation",q)
        print(a["name"],"left hand from the staff",np.round(off,2).tolist())
    t=add(np.arange(n)/30,"SCALAR"); a["channels"]=[c for c in a["channels"] if (c["target"]["node"],c["target"]["path"]) not in new]
    t2=add([0,(n-1)/30],"SCALAR")
    for (node,path),val in new.items():
        val=np.array(val); const=np.ptp(val,0).max()<1e-7; a["samplers"].append({"input":t2 if const else t,"output":add(val[[0,-1]] if const else val,"VEC3" if path=="translation" else "VEC4"),"interpolation":"LINEAR"}); a["channels"].append({"sampler":len(a["samplers"])-1,"target":{"node":node,"path":path}})
    used=sorted({c["sampler"] for c in a["channels"]}); mp={o:i for i,o in enumerate(used)}; a["samplers"]=[a["samplers"][o] for o in used]
    for c in a["channels"]: c["sampler"]=mp[c["sampler"]]
# at rest too the staff lies so
pn=N[nm["pole"]]
while len(blob)%4: blob.append(0)
J["buffers"]=[{"byteLength":len(blob)}]; js=json.dumps(J,separators=(",",":")).encode(); js+=b" "*(-len(js)%4)
open(DST,"wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+bytes(blob)); print("wrote",DST)
