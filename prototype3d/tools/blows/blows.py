"""The six blows of the staff, drawn by hand: two-handed, low and wide, the hips lead and the staff follows.
blows.py ../../assets/hero3/hero.glb WHOLE.glb, then pack.py WHOLE.glb ../../assets/hero3/blows.glb. How far he goes is drawn into the hips (reach.gd moves his real body by it).
x to his left, y up, z ahead; metres of the model before the 1.12."""
import sys,json,struct
sys.path.insert(0,"C:/Work/GAME/prototype3d/tools/hero3")
SRC,DST=sys.argv[1:3]; sys.argv=["moves.py",SRC,DST]; MP="C:/Work/GAME/prototype3d/tools/hero3/moves.py"
me_=__file__; __file__=MP; s_=open(MP).read(); exec(s_[:s_.index("clip={a")]); __file__=me_
from scipy.interpolate import PchipInterpolator as Pch
clip={a["name"]:a for a in J["animations"]}
idle,_=pose(clip["idle"],0); hold,_=pose(clip["slam"],9); FPS=60
W=world(hold); pol=W[nm["pole"]]; sc=np.linalg.norm(pol[:3,:3],axis=0); pn=pol.copy(); pn[:3,:3]/=sc
REL={s:np.linalg.inv(pn)@W[nm["hand"+s]] for s in("_r","_l")}
for s in REL: REL[s][:3,:3]/=np.linalg.norm(REL[s][:3,:3],axis=0)
W0=world(idle); LEN={q:np.linalg.norm(W0[nm[q[1]]][:3,3]-W0[nm[q[0]]][:3,3])+np.linalg.norm(W0[nm[q[2]]][:3,3]-W0[nm[q[1]]][:3,3]) for q in(("upperarm_r","lowerarm_r","hand_r"),("thigh_r","calf_r","foot_r"))}; ARM,LEG=LEN.values()
Ry=lambda a:Ro.from_rotvec([0,np.radians(a),0]).as_matrix()
FOOT={s:(Ro.from_rotvec([0,-np.arctan2(*(W0[nm["ball"+s]]-W0[nm["foot"+s]])[[0,2],3]),0]).as_matrix()@W0[nm["foot"+s]][:3,:3]) for s in("_l","_r")}; ANK=W0[nm["foot_r"]][1,3]
# every key: t | hip x,y(height),z, yaw, lean ahead, tilt | chest yaw over the hips, bend | hand x,y,z from the breastbone in the chest's yaw | staff azimuth, elevation | left foot x,z,yaw,lift | right foot x,z,yaw,lift
# azimuth 0 ahead, 90 to his left; feet are measured in the world that goes with him
G=dict(hx=0,hy=.80,hz=0,hr=0,hl=4,ht=0,cy=0,cb=6,px=-.10,py=-.18,pz=.30,az=35,el=25,lx=.20,lz=.16,lr=12,lh=0,rx=-.20,rz=-.16,rr=-35,rh=0)   # on guard
def K(t,base=None,**k): d=dict(base or G); d.update(k); d["t"]=t; return d
B={}
# 1: a step with the left foot and a chop from over the right shoulder down to the left
w=K(.17,hr=-38,hy=.80,hz=-.10,cy=-30,cb=-6,hl=-4,px=-.14,py=.20,pz=.12,az=-165,el=42,lz=.10,lh=.10,lx=.16,rz=-.26)
h=K(.31,hr=22,hy=.66,hz=.10,cy=24,cb=20,hl=12,px=-.02,py=-.16,pz=.42,az=-4,el=-2,lx=.24,lz=.44,lr=8,rx=-.20,rz=-.42,rr=-48,rh=.03)
B["attack1"]=(.78,.31,.55,[K(0),w,K(.25,h,hr=-4,cy=-4,cb=8,hy=.71,hz=.04,py=.14,pz=.34,px=-.08,az=-22,el=52,lh=.02,lz=.42),h,K(.37,h,hr=34,cy=32,cb=26,px=.06,py=-.34,pz=.34,az=42,el=-22,hy=.64),K(.52,h,hr=36,cy=32,cb=24,px=.07,py=-.35,pz=.33,az=50,el=-22,hy=.65),K(.78)])
# 2: from there back, flat and wide at the height of the ribs, the right foot comes through
w=K(.15,hr=50,cy=34,hy=.72,hz=-.04,cb=10,hl=6,px=.12,py=-.16,pz=.26,az=128,el=4,lx=.20,lz=.20,lr=40,rx=-.16,rz=-.20,rr=0,rh=.07)
h=K(.29,hr=-16,cy=-20,hy=.66,hz=.08,cb=12,hl=10,px=-.08,py=-.14,pz=.42,az=2,el=0,lx=.24,lz=-.36,lr=50,lh=.03,rx=-.20,rz=.42,rr=-6)
B["attack2"]=(.80,.29,.55,[K(0),w,K(.22,h,hr=18,cy=10,az=72,el=3,px=.04,rh=.05,rz=.25,lz=-.15),h,K(.36,h,hr=-44,cy=-40,az=-92,el=8,px=-.16,pz=.34,py=-.08),K(.52,h,hr=-50,cy=-42,az=-112,el=14,px=-.16,pz=.30,py=-.06),K(.80)])
# 3: he leaps, turns once in the air and brings it down with all his weight
u=K(.20,hr=-60,cy=-34,hy=.62,cb=14,hl=10,px=-.14,py=-.10,pz=.22,az=-170,el=-8,lx=.22,lz=.14,rx=-.22,rz=-.16)
a=K(.42,hr=-250,cy=-20,hy=1.16,cb=-10,hl=-8,px=-.06,py=.26,pz=.16,az=-395,el=62,lx=.14,lz=.10,lh=.52,lr=-250,rx=-.12,rz=-.18,rh=.38,rr=-270)
h=K(.60,hr=-352,cy=8,hy=.56,cb=34,hl=20,px=-.02,py=-.34,pz=.44,az=-362,el=-22,lx=.24,lz=.40,lr=-350,rx=-.24,rz=-.40,rr=-400,rh=.03)
B["attack3"]=(1.10,.60,1.15,[K(0),K(.10,u,hr=-30,cy=-20,hy=.70,az=-70,el=10),u,K(.31,a,hr=-150,hy=.98,az=-270,el=25,lh=.28,rh=.20,lr=-120,rr=-150),a,K(.53,h,hy=.86,hr=-335,cb=10,py=.10,pz=.38,az=-362,el=45,lh=.22,rh=.18,cy=0),h,K(.64,h,hy=.53,cb=38,el=-25),K(.84,h,hy=.55,cb=34),K(1.10,hr=-360,az=-325,lr=-348,rr=-395)])
# the jab: all of him behind the point
w=K(.16,hr=-62,cy=-22,hy=.70,hz=-.16,cb=4,hl=0,px=-.20,py=-.10,pz=.00,az=3,el=-1,lx=.14,lz=.14,lh=.08,rx=-.20,rz=-.30,rr=-60)
h=K(.28,hr=-30,cy=6,hy=.60,hz=.20,cb=14,hl=12,px=-.04,py=-.02,pz=.50,az=0,el=1,lx=.16,lz=.58,lr=4,rx=-.20,rz=-.48,rr=-60,rh=.04)
B["jab"]=(.72,.28,.75,[K(0),w,h,K(.34,h,hz=.22,hy=.59),K(.46,h,hz=.20),K(.72)])
# the sweep: a whole turn, low, both feet passing round each other
w=K(.16,hr=48,cy=34,hy=.66,cb=14,hl=8,px=.12,py=-.20,pz=.26,az=130,el=-4,lx=.22,lz=.10,rx=-.22,rz=-.10)
def rnd(t,d,**k):
    r=np.radians(d); f=lambda x,z:(x*np.cos(r)+z*np.sin(r),-x*np.sin(r)+z*np.cos(r)); l,q=f(.26,.22),f(-.26,-.22)
    return K(t,w,hr=d,cy=-34,az=d-60,el=-3,px=-.08,pz=.40,py=-.26,hy=.60,cb=16,lx=l[0],lz=l[1],lr=d+12,rx=q[0],rz=q[1],rr=d-35,**k)
B["sweep"]=(.90,.36,.25,[K(0),w,rnd(.25,-40,rh=.10),rnd(.33,-140,lh=.10),rnd(.41,-240,rh=.10),rnd(.50,-330),K(.64,rnd(.64,-372),az=-462,el=6,cy=-44),K(.90,hr=-360,az=-325,lr=-348,rr=-395)])
# the slam: straight up with the staff overhead, and down
u=K(.22,hy=.54,cb=24,hl=14,px=-.04,py=-.36,pz=.30,az=0,el=-20,lx=.22,lz=.06,rx=-.22,rz=-.06,rr=-12)
a=K(.50,u,hy=1.75,cb=-20,hl=-10,px=-.04,py=.34,pz=.06,az=0,el=118,lh=1.10,rh=.92,lz=-.10,rz=-.26)
h=K(.69,hy=.52,cb=40,hl=24,px=-.02,py=-.36,pz=.44,az=0,el=-24,lx=.28,lz=.30,rx=-.28,rz=-.26,rr=-40)
B["slam"]=(1.20,.69,0.,[K(0),u,K(.36,a,hy=1.35,el=75,py=.16,pz=.28,lh=.58,rh=.50,cb=-4),a,K(.60,a,hy=1.28,el=70,pz=.30,py=.30,cb=4,lh=.55,rh=.48,lz=.16,rz=-.2),h,K(.74,h,hy=.49,el=-26),K(.95,h,hy=.51),K(1.20)])
def track(ks):
    t=np.array([k["t"] for k in ks]); return {n:Pch(t,np.array([k[n] for k in ks],float)) for n in G}
def leg(P,s,at,yaw,pitch):
    W=world(P); A,Bb,C=(W[nm[q+s]] for q in("thigh","calf","foot")); pa,pb,pc=A[:3,3],Bb[:3,3],C[:3,3]; l1,l2=np.linalg.norm(pb-pa),np.linalg.norm(pc-pb); d=at-pa; r=np.clip(np.linalg.norm(d),.2,(l1+l2)*.995); d=unit(d)
    out=Ry(yaw)@np.array([.25*(1 if s=="_l" else -1),.1,1.]); be=unit(out-d*(out@d)); x=(l1*l1-l2*l2+r*r)/(2*r); kn=pa+d*x+be*np.sqrt(max(0,l1*l1-x*x))
    Ra=aim(pb-pa,kn-pa)@A[:3,:3]; k=Ra@A[:3,:3].T; Rb=aim(k@(pc-pb),pa+d*r-kn)@k@Bb[:3,:3]; up=W[par[nm["thigh"+s]]][:3,:3]; q=lambda m:Ro.from_matrix(m).as_quat()
    ft=Ry(yaw)@Ro.from_rotvec([np.radians(pitch),0,0]).as_matrix()@FOOT[s]; P[nm["thigh"+s]][1]=q(up.T@Ra); P[nm["calf"+s]][1]=q(Ra.T@Rb); P[nm["foot"+s]][1]=q(Rb.T@ft); return np.linalg.norm(at-pa)-(l1+l2)
def frame(p,mem):
    P=copy(idle)
    for n in nm:
        if n.split("_")[0] in("index","middle","ring","pinky","thumb"): P[nm[n]][1]=hold[nm[n]][1]
    i=nm["pelvis"]; R0=W0[i][:3,:3]; up=world(P)[par[i]]; R=Ry(p["hr"])@Ro.from_euler("xz",[p["hl"],p["ht"]],degrees=True).as_matrix()
    P[i][1]=Ro.from_matrix(up[:3,:3].T@R@R0).as_quat(); P[i][0]=up[:3,:3].T@(np.array([p["hx"],p["hy"],p["hz"]])-up[:3,3])
    ax=Ry(p["hr"])
    for n,k in(("spine_01",.3),("spine_02",.35),("spine_03",.35)): turn(P,n,(0,1,0),p["cy"]*k); turn(P,n,ax@Ry(p["cy"])@np.array([1.,0,0]),p["cb"]*k)
    face=p["hr"]+p["cy"]; look=0 if abs(p["hr"])<75 else p["hr"] if p["hr"]>-300 else -360
    k=np.clip(look-face,-65,65); turn(P,"neck_01",(0,1,0),k*.4); turn(P,"head",(0,1,0),k*.6); turn(P,"head",Ry(face+k)@np.array([1.,0,0]),-.7*(p["cb"]+p["hl"]))
    miss=0
    for s,q in(("_l","l"),("_r","r")): miss=max(miss,leg(P,s,np.array([p[q+"x"],ANK+p[q+"h"]+(.0),p[q+"z"]]),p[q+"r"],min(40,p[q+"h"]*160) if p[q+"h"]<.2 else 32))
    W=world(P); C=W[nm["spine_03"]][:3,3]+np.array([0,.20,0]); F=Ry(face); a,e=np.radians(p["az"]),np.radians(p["el"]); u=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]); at=C+F@np.array([p["px"],p["py"],p["pz"]])
    al={"_r":0.,"_l":mem.get("al",-.42)}; sh={s:W[nm["upperarm"+s]][:3,3] for s in al}
    best=min(np.arange(-.60,-.19,.02),key=lambda x:(max(0,np.linalg.norm(at+u*x-sh["_l"])-ARM*.9)+.25*abs(x-al["_l"])+.02*abs(x+.42))); al["_l"]=al["_l"]+np.clip(best-al["_l"],-.03,.03); mem["al"]=al["_l"]
    for _ in range(40):                                     # the staff comes as near as both arms need
        for s in al: d=at+u*al[s]-sh[s]; r=np.linalg.norm(d); at=at-unit(d)*max(0,r-ARM*.93)*.6+unit(d)*max(0,.17-r)*.5
    T=np.eye(4); T[:3,:3]=aim((0,1,0),u) if u[1]>-.98 else np.eye(3); T[:3,3]=at; err=0
    for s,sd in(("_r",-1),("_l",1)):
        y=REL[s][:3,1]; y=np.array([y[0],0,y[2]]); y/=np.linalg.norm(y); fo=unit(at+u*al[s]-sh[s]); elb=Ry(face)@np.array([sd*.75,-.75,-.15])
        for _ in range(4):
            g=T[:3,:3].T@fo; want=np.arctan2(g[0],g[2]); have=np.arctan2(y[0],y[2]); f=want-have; old=mem.get("f"+s)
            if old is not None: f=old+np.clip((f-old+np.pi)%(2*np.pi)-np.pi,-.16,.16)
            H=T@np.block([[Ro.from_rotvec([0,f,0]).as_matrix(),np.array([[0],[al[s]],[0]])],[np.zeros((1,3)),1]])@np.block([[REL[s][:3,:3],(REL[s][:3,3]-np.array([0,REL[s][1,3],0]))[:,None]],[np.zeros((1,3)),1]])
            d=H[:3,3]-sh[s]; r=min(np.linalg.norm(d),ARM*.99); be=unit(elb-unit(d)*(elb@unit(d))); fo=unit(unit(d)*.75-be*.45)
        mem["f"+s]=f; err=max(err,np.linalg.norm(d)-ARM*.99); reach(P,s,H[:3,3],H[:3,:3],elb)
    W=world(P); i=nm["pole"]; X=np.linalg.inv(W[par[i]])@T; P[i][0]=X[:3,3]/1; P[i][1]=Ro.from_matrix(X[:3,:3]/np.linalg.norm(X[:3,:3],axis=0)).as_quat()
    lag=np.clip(-mem.get("spin",0)*.04,-35,35)
    for n in range(8): turn(P,"tail_%d"%n,(0,1,0),lag*.22)
    return P,err,miss,T
OUTC={}
for name,(length,hit,way,ks) in B.items():
    tr=track(ks); mem={}; fr=[]; E=[];Mi=[]; n=int(round(length*FPS))
    for s0 in range(14): frame({q:float(c(0)) for q,c in tr.items()},mem)
    for f in range(n+1):
        t=f/FPS; p={q:float(c(t)) for q,c in tr.items()}; mem["spin"]=float(tr["hr"](t,1)); P,e,m,T=frame(p,mem); fr.append((P,T)); E.append(e); Mi.append(m)
    OUTC[name]=(length,hit,way,fr); print(name,"frames",n+1,"arm short by",round(max(E),3),"at",round(np.argmax(E)/FPS,2),"leg short by",round(max(Mi),3),"at",round(np.argmax(Mi)/FPS,2))

# ---- written into the model; the way goes to data/blows.json
if DST!='x':
    blob=bytearray(b.b); views,acc=J["bufferViews"],J["accessors"]
    def add(arr,kind):
        arr=np.asarray(arr,np.float32)
        while len(blob)%4: blob.append(0)
        views.append({"buffer":0,"byteOffset":len(blob),"byteLength":arr.nbytes}); blob.extend(arr.tobytes()); a={"bufferView":len(views)-1,"componentType":5126,"count":len(arr),"type":kind}
        if kind=="SCALAR": a["min"],a["max"]=[float(arr.min())],[float(arr.max())]
        acc.append(a); return len(acc)-1
    loose=("cape","plume","tail")
    def write(name,F):
        n=len(F); t=add(np.arange(n)/FPS,"SCALAR"); S,C=[],[]
        for i in range(len(N)):
            if N[i].get("name","").startswith(loose) or i not in {c["target"]["node"] for c in clip["idle"]["channels"]}: continue
            for k,path,kind in ((0,"translation","VEC3"),(1,"rotation","VEC4")):
                v=np.array([f[i][k] for f in F])
                if k: 
                    for z in range(1,n):
                        if v[z]@v[z-1]<0: v[z]*=-1
                S.append({"input":t,"output":add(v,kind),"interpolation":"LINEAR"}); C.append({"sampler":len(S)-1,"target":{"node":i,"path":path}})
        J["animations"]=[a for a in J["animations"] if a["name"]!=name]+[{"name":name,"samplers":S,"channels":C}]; print(name,n,"frames")
    for name,(length,hit,way,fr) in OUTC.items():              # the way is drawn into the pelvis: reach.gd moves his real body by it, and walls stop him
        F=[]
        for f,(P,T) in enumerate(fr):
            k=float(np.clip((f/FPS-hit*.35)/(hit*.65+.03),0,1)); P=copy(P); i=nm["pelvis"]; up=world(P)[par[i]]; P[i][0]=P[i][0]+np.linalg.inv(up[:3,:3])@np.array([0,0,way*k*k*(3-2*k)]); F.append(P)
        write(name,F)
    while len(blob)%4: blob.append(0)
    J["buffers"]=[{"byteLength":len(blob)}]; js=json.dumps(J,separators=(",",":")).encode(); js+=b" "*(-len(js)%4)
    open(DST,"wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+bytes(blob)); print("wrote",DST)
    json.dump({k:{"length":v[0],"hit":v[1],"way":round(v[2]*1.12,2),"from":round(v[1]*.35,2),"to":round(v[1]+.03,2)} for k,v in OUTC.items()},open(DST.replace(".glb",".json"),"w"),indent=1)
    np.savez(DST.replace(".glb",".npz"),**{k:np.array([f[1] for f in v[3]]) for k,v in OUTC.items()})
