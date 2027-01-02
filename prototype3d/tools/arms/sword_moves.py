"""What he does with a sword in his right fist, drawn by hand like tools/blows/blows.py: the left hand balances and the hips lead.
sword_moves.py hero.glb WHOLE.glb [x], then tools/blows/pack.py WHOLE.glb assets/arms/sword_moves.glb attack1,...,jump. Besides the blows: how he stands, walks and runs with it,
where his right arm does what his left arm does, seen in a mirror and half a stride later."""
import sys,os
IN,OUT=sys.argv[1:3]; HERE=os.path.dirname(os.path.abspath(__file__)).replace("\\","/"); sys.argv=["blows.py",IN,"x"]; __file__=HERE+"/../blows/blows.py"; s__=open(__file__).read(); exec(s__[:s__.index("OUTC={}")]); WRITE=s__[s__.index("    blob=bytearray(b.b)"):s__.index("    for name,(length,hit,way,fr)")]; TAIL=s__[s__.index("    while len(blob)%4: blob.append(0)\n    J["):s__.index("    json.dump(")]
G.update(px=-.26,py=-.30,pz=.26,az=14,el=-12,ax=.24,ay=-.10,af=.26,fr=0); B={}
on=G
# 1: from over the right shoulder down across him to the left; the left hand points the way and is drawn back
w=K(.18,hr=-42,cy=-30,hy=.78,hz=-.08,cb=-6,hl=-4,px=-.28,py=.24,pz=-.02,az=-158,el=46,ax=.10,ay=.06,af=.46,lz=.14,lh=.09,lx=.15,rz=-.26)
h=K(.31,hr=20,cy=26,hy=.66,hz=.12,cb=20,hl=12,px=-.06,py=.00,pz=.54,az=-4,el=2,ax=.40,ay=-.16,af=-.06,lx=.22,lz=.48,lr=8,rx=-.20,rz=-.44,rr=-48,rh=.03)
B["attack1"]=(.74,.31,.60,[K(0),K(.09,w,hr=-20,cy=-14,hy=.80,px=-.36,py=-.02,pz=.20,az=-48,el=52,lh=.05,lz=.15),w,K(.25,h,hr=-8,cy=-8,cb=8,hy=.71,hz=.04,px=-.18,py=.26,pz=.34,az=-34,el=60,lh=.02,lz=.44,ax=.28,ay=0,af=.26),h,K(.37,h,hr=34,cy=34,cb=26,px=.12,py=-.30,pz=.38,az=62,el=-28,hy=.64,ax=.44,ay=-.10,af=-.18),K(.50,h,hr=36,cy=34,cb=22,px=.14,py=-.32,pz=.32,az=84,el=-24,hy=.66,ax=.42,ay=-.12,af=-.16),K(.74)])
# 2: back from there, flat and rising, the right foot comes through
w=K(.13,hr=46,cy=38,hy=.72,hz=-.02,cb=12,hl=6,px=.16,py=-.18,pz=.24,az=138,el=-4,ax=.30,ay=-.22,af=.14,lx=.20,lz=.22,lr=40,rx=-.16,rz=-.20,rr=0,rh=.07)
h=K(.25,hr=-10,cy=-14,hy=.67,hz=.10,cb=10,hl=8,px=-.16,py=-.04,pz=.54,az=6,el=4,ax=.42,ay=-.04,af=.06,lx=.24,lz=-.36,lr=50,lh=.03,rx=-.20,rz=.46,rr=-6)
B["attack2"]=(.72,.25,.60,[K(0),w,K(.19,h,hr=20,cy=12,px=.02,pz=.48,py=-.10,az=78,el=0,rh=.05,rz=.28,lz=-.15,ax=.36,ay=-.14,af=.12),h,K(.31,h,hr=-40,cy=-36,px=-.42,pz=.34,py=.08,az=-84,el=22,ax=.46,ay=.04,af=-.02),K(.44,h,hr=-48,cy=-40,px=-.44,pz=.18,py=.14,az=-116,el=34,ax=.44,ay=.04,af=0),K(.72)])
# 3: a whole turn with the blade out, off the ground, and down with all his weight
u=K(.16,hr=-48,cy=-34,hy=.62,cb=14,hl=10,px=-.30,py=-.14,pz=.10,az=-150,el=-6,ax=.12,ay=-.10,af=.40,lx=.22,lz=.14,rx=-.22,rz=-.16)
a=K(.40,hr=-262,cy=-14,hy=1.14,cb=-10,hl=-8,px=-.22,py=.34,pz=.12,az=-420,el=64,ax=.36,ay=.10,af=.24,lx=.14,lz=.10,lh=.50,lr=-250,rx=-.12,rz=-.18,rh=.38,rr=-270)
h=K(.56,hr=-350,cy=8,hy=.56,cb=34,hl=20,px=-.06,py=-.22,pz=.54,az=-362,el=-20,ax=.46,ay=-.02,af=-.14,lx=.24,lz=.44,lr=-350,rx=-.24,rz=-.40,rr=-400,rh=.03)
B["attack3"]=(1.05,.56,1.15,[K(0),u,K(.28,a,hr=-150,cy=-30,hy=.98,cb=4,px=-.34,py=-.02,pz=.34,az=-190,el=8,ax=.40,ay=-.04,af=.10,lh=.28,rh=.20,lr=-120,rr=-150),a,K(.49,h,hy=.86,hr=-335,cb=10,px=-.14,py=.24,pz=.40,az=-364,el=46,ax=.40,ay=.06,af=.10,lh=.16,rh=.16,lz=.34),h,K(.62,h,hy=.53,el=-26,py=-.28),K(.80,h,hy=.56,el=-22),K(1.05,hr=-360,az=-342,lr=-348,rr=-395)])
# the thrust: a long lunge, the left arm flies back
w=K(.15,hr=-58,cy=-24,hy=.72,hz=-.14,cb=2,hl=0,px=-.26,py=-.06,pz=-.04,az=2,el=2,ax=.06,ay=-.02,af=.46,lx=.14,lz=.14,lh=.10,rx=-.20,rz=-.30,rr=-60)
h=K(.26,hr=-34,cy=16,hy=.56,hz=.24,cb=14,hl=14,px=-.06,py=.04,pz=.60,az=0,el=0,ax=.42,ay=.16,af=-.34,lx=.16,lz=.66,lr=4,rx=-.20,rz=-.54,rr=-62,rh=.04)
B["jab"]=(.70,.26,.90,[K(0),w,h,K(.33,h,hz=.27,hy=.55),K(.44,h,hz=.24,hy=.57,pz=.56),K(.70)])
# the sweep: once round him, low, the arm at its full length
w=K(.14,hr=46,cy=38,hy=.66,cb=14,hl=8,px=.16,py=-.16,pz=.24,az=140,el=0,ax=.32,ay=-.18,af=.16,lx=.22,lz=.10,rx=-.22,rz=-.10)
def rnd(t,d,o=-45,**k):
    r=np.radians(d); f=lambda x,z:(x*np.cos(r)+z*np.sin(r),-x*np.sin(r)+z*np.cos(r)); l,q=f(.26,.22),f(-.26,-.22)
    return K(t,w,hr=d,cy=-24,az=d+o,el=-3,px=-.36,pz=.40,py=-.14,hy=.60,cb=14,ax=.46,ay=-.02,af=-.08,lx=l[0],lz=l[1],lr=d+12,rx=q[0],rz=q[1],rr=d-35,**k)
B["sweep"]=(.86,.34,.25,[K(0),w,rnd(.23,-40,o=60,rh=.10),rnd(.32,-145,o=15,lh=.10),rnd(.40,-240,o=-20,rh=.10),rnd(.49,-330),K(.62,rnd(.62,-372),az=-452,el=10,cy=-34),K(.86,hr=-360,az=-342,lr=-348,rr=-395)])
# the slam: straight up, the sword high, and down
u=K(.20,hy=.54,cb=24,hl=14,px=-.26,py=-.28,pz=.22,az=-10,el=-14,ax=.28,ay=-.26,af=.20,lx=.22,lz=.06,rx=-.22,rz=-.06,rr=-12)
a=K(.48,u,hy=1.75,cb=-20,hl=-10,px=-.16,py=.42,pz=.00,az=0,el=122,ax=.34,ay=.20,af=.30,lh=1.10,rh=.92,lz=-.10,rz=-.26)
h=K(.67,hy=.52,cb=40,hl=24,px=-.06,py=-.28,pz=.52,az=0,el=-22,ax=.44,ay=.0,af=-.16,lx=.28,lz=.34,rx=-.28,rz=-.26,rr=-40)
B["slam"]=(1.15,.67,0.,[K(0),u,K(.34,a,hy=1.35,el=80,py=.24,pz=.26,lh=.58,rh=.50,cb=-4),a,K(.58,a,hy=1.28,el=72,pz=.34,py=.36,cb=4,lh=.55,rh=.48,lz=.16,rz=-.2),h,K(.72,h,hy=.49,el=-26),K(.92,h,hy=.51),K(1.15)])
# the sword held up, two fingers to the blade
u=K(.28,hy=.88,hr=-10,cy=-6,cb=-6,hl=-2,px=-.16,py=.36,pz=.24,az=0,el=86,ax=-.02,ay=.16,af=.34,lx=.16,lz=.14,rx=-.16,rz=-.10)
B["raise"]=(.95,.30,0.,[K(0),u,K(.60,u,hy=.89),K(.95)])
# ---- how he stands on guard between the blows is the clip "idle" below; every blow begins and ends in it
GR=REL["_r"]; Tg=np.linalg.inv(GR)
JN=[N[i]["name"] for i in J["skins"][0]["joints"]]; RG={n:np.linalg.inv(IB[q])[:3,:3] for q,n in enumerate(JN)}; RG={n:m/np.linalg.norm(m,axis=0) for n,m in RG.items()}
ori=lambda m:m[:3,:3]/np.linalg.norm(m[:3,:3],axis=0); MX=np.diag([-1.,1,1]); ARMS=("clavicle","upperarm","lowerarm","hand"); FING=("index","middle","ring","pinky","thumb")
def point(P,az,el,k):
    """turns the wrist so that the blade goes towards this direction, k of the way, and lays the sword in the fist"""
    W=world(P); i=nm["hand_r"]; X=W[i].copy(); X[:3,:3]=ori(X); T=X@Tg; a,e=np.radians(az),np.radians(el); u=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]); v=np.cross(T[:3,1],u); n=np.linalg.norm(v); an=np.arctan2(n,T[:3,1]@u); R=Ro.from_rotvec(v/max(n,1e-9)*min(an*k,np.radians(55))).as_matrix()
    P[i][1]=Ro.from_matrix(ori(W[par[i]]).T@R@X[:3,:3]).as_quat(); lay(P)
def lay(P):
    i=nm["pole"]; W=world(P); X=W[nm["hand_r"]].copy(); X[:3,:3]=ori(X); L=np.linalg.inv(W[par[i]])@(X@Tg); P[i][0]=L[:3,3]; P[i][1]=Ro.from_matrix(ori(L)).as_quat()
def fist(P):
    for n in nm:
        if n.endswith("_r") and n.split("_")[0] in FING: P[nm[n]][1]=hold[nm[n]][1]
def walkers():
    O={}
    for name,half,az,el,k in(("idle",0,14,-30,.75),("walk",1,-6,-26,.7),("run",1,-24,22,.85),("crouch",0,12,6,.7),("sneak",1,10,4,.7),("jump",0,-6,20,.6)):
        a=clip[name]; L=max(float(b.acc(a["samplers"][c["sampler"]]["input"]).max()) for c in a["channels"]); n=int(round(L*30)); fr=[]
        for f in range(n+1):
            P,_=pose(a,f); P=copy(P); g=(f+n/2)%n if half else f; Q=copy(pose(a,int(round(g)))[0]); W=world(Q); ch=ori(W[nm["spine_03"]])@RG["spine_03"].T
            want={q:MX@(ch.T@ori(W[nm[q+"_l"]])@RG[q+"_l"].T)@MX@RG[q+"_r"] for q in ARMS}
            for q in ARMS:
                W=world(P); cn=ori(W[nm["spine_03"]])@RG["spine_03"].T; i=nm[q+"_r"]; P[i][1]=Ro.from_matrix(ori(W[par[i]]).T@cn@want[q]).as_quat()
            fist(P); point(P,az,el,k); fr.append(P)
        if name!="jump": fr[-1]=copy(fr[0])
        W=world(fr[0]); print(name,n+1,"frames; the blade goes",np.round(ori(W[nm["pole"]])[:,1],2),"fist",np.round(W[nm["pole"]][:3,3],2),"low tip",round(min((world(q)[nm["pole"]]@np.array([0,1.02,0,1]))[1] for q in fr[::3]),2)); O[name]=fr
    return O
WALK=walkers(); READY=WALK["idle"][0]
src=s__[s__.index("def frame(p,mem):"):s__.index("OUTC={}")]; cut=src.index("    W=world(P); C=W[nm[\"spine_03\"]]"); exec(src[:cut].replace("def frame(p,mem):","def body(p,mem):")+"    return P,miss,face\n")
def frame(p,mem):
    P,miss,face=body(p,mem); W=world(P); C=W[nm["spine_03"]][:3,3]+np.array([0,.20,0]); F=Ry(face); err=0
    dirn=lambda az,el:np.array([np.sin(np.radians(az))*np.cos(np.radians(el)),np.sin(np.radians(el)),np.cos(np.radians(az))*np.cos(np.radians(el))]); u=dirn(p["az"],p["el"]); vel=dirn(p["az"]+p["daz"]*.01,p["el"]+p["del"]*.01)-u; spd=np.linalg.norm(vel)/.01
    sh=W[nm["upperarm_r"]][:3,3]; at=C+F@np.array([p["px"],p["py"],p["pz"]]); T=np.eye(4); T[:3,:3]=aim((0,1,0),u) if u[1]>-.98 else np.eye(3); T[:3,3]=at; elb=F@np.array([-.75,-.75,-.15]); fo=unit(at-sh)
    for _ in range(6):
        g=T[:3,:3].T@fo; g[1]=0; s_=np.linalg.norm(g); cm=np.arctan2(-g[2],g[0]); v=T[:3,:3].T@vel; cv=np.arctan2(-v[2],v[0]); old=mem.get("f"); wrap=lambda q:(q+np.pi)%(2*np.pi)-np.pi
        d=wrap(cv-cm); d=d if abs(d)<np.pi/2 else wrap(d+np.pi); f=cm+np.clip(d,-1.25,1.25)*np.clip(spd/6,0,1)*(1-.5*s_)          # the edge leads, as far as the wrist allows
        if old is not None: f=old+np.clip(wrap(f-old),-.20,.20)
        X=T.copy(); X[:3,:3]=T[:3,:3]@Ro.from_rotvec([0,f,0]).as_matrix(); H=X@GR; d=H[:3,3]-sh; r=np.linalg.norm(d)
        if r>ARM*.985: T[:3,3]-=unit(d)*(r-ARM*.985)
        be=unit(elb-unit(d)*(elb@unit(d))); fo=unit(unit(d)*.8-be*.35)
    mem["f"]=f; reach(P,"_r",H[:3,3],H[:3,:3],elb); err=max(0,np.linalg.norm(H[:3,3]-sh)-ARM*.99); mem["edge"]=abs(unit(vel)@X[:3,0]) if spd>8 else None
    W=world(P); al=C+F@np.array([p["ax"],p["ay"],p["af"]]); sl=W[nm["upperarm_l"]][:3,3]; d=al-sl; al=sl+unit(d)*min(np.linalg.norm(d),ARM*.96); HH=ori(W[nm["hand_l"]]); ln=ori(W[nm["lowerarm_l"]]); el_=F@np.array([.7,-.75,-.25]); reach(P,"_l",al,HH,el_)
    W=world(P); fo=unit(W[nm["hand_l"]][:3,3]-W[nm["lowerarm_l"]][:3,3]); hn=W[nm["middle_01_l"]][:3,3]-W[nm["hand_l"]][:3,3]; P[nm["hand_l"]][1]=Ro.from_matrix(ori(W[par[nm["hand_l"]]]).T@aim(hn,fo)@ori(W[nm["hand_l"]])).as_quat()
    for n in nm:
        if n.endswith("_l") and n.split("_")[0] in FING: P[nm[n]][1]=idle[nm[n]][1]
    lay(P); lag=np.clip(-mem.get("spin",0)*.04,-35,35)
    for n in range(8): turn(P,"tail_%d"%n,(0,1,0),lag*.22)
    return P,err,miss,X
OUTC={}
for name,(length,hit,way,ks) in B.items():
    tr=track(ks); mem={}; fr=[]; E=[]; Mi=[]; Ed=[]; n=int(round(length*FPS)); at_=lambda t:{**{q:float(c(t)) for q,c in tr.items()},"daz":float(tr["az"](t,1)),"del":float(tr["el"](t,1))}
    for _ in range(14): frame(at_(0),mem)
    for f in range(n+1):
        t=f/FPS; mem["spin"]=float(tr["hr"](t,1)); P,e,m,T=frame(at_(t),mem); E.append(e); Mi.append(m); Ed.append(mem["edge"]) if mem["edge"] is not None else 0
        k=float(np.clip((t-hit*.35)/(hit*.65+.03),0,1)); i=nm["pelvis"]; up=world(P)[par[i]]; P[i][0]=P[i][0]+np.linalg.inv(up[:3,:3])@np.array([0,0,way*k*k*(3-2*k)]); blend=min(1,t/.15,(length-t)/.20); blend=max(0,blend); blend=blend*blend*(3-2*blend)
        if blend<1:                                                     # out of his stand and back into it
            R=copy(READY); i=nm["pelvis"]; R[i][0]=R[i][0]+(np.linalg.inv(up[:3,:3])@np.array([0,0,way]) if t>length/2 else 0); P=mix(R,P,blend); lay(P)
        fr.append(P)
    tip=np.array([(world(q)[nm["pole"]]@np.array([0,1.,0,1]))[:3] for q in fr]); v=np.linalg.norm(np.diff(tip,axis=0),axis=1)*FPS; OUTC[name]=(length,hit,way,fr)
    print("   tip m/s",v[::3].round().astype(int).tolist())
    print(name,n+1,"arm short",round(max(E),3),"leg short",round(max(Mi),3),"| tip fastest",round(v.max(),1),"m/s at",round(v.argmax()/FPS,2),"lands",hit,"| edge leads",round(float(np.mean(Ed)),2) if Ed else "-")
CLIPS={**{n:v[3] for n,v in OUTC.items()},**WALK}
if len(sys.argv)>0 and OUT!="x":
    import textwrap
    exec(textwrap.dedent(WRITE)); F60=FPS
    for name,F in CLIPS.items(): FPS=30 if name in WALK else F60; write(name,F)
    DST=OUT; exec(textwrap.dedent(TAIL))
