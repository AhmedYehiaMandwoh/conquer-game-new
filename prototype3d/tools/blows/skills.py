"""The great blows of the bar, drawn by hand like blows.py, with three things more: the staff may grow (k), he may let go of it (g 0), and then it
stands by itself where q* says. skills.py IN.glb OUT.glb ('x': only the frames, in OUTC)."""
import sys
IN,OUT=sys.argv[1:3]; sys.argv=["blows.py",IN,"x"]; __file__="C:/Work/GAME/prototype3d/tools/blows/blows.py"; s__=open(__file__).read(); exec(s__[:s__.index("OUTC={}")]); WRITE=s__[s__.index("    blob=bytearray(b.b)"):s__.index("    for name,(length,hit,way,fr) in OUTC.items():")]
G.update(g=1,k=1,qx=0,qz=.45,qy=0,ax=.30,ay=-.35,af=.15); B={}
# ---- the pillar: he plants it, springs onto its head, it grows and lifts him; down he comes with all of it
p0=K(.20,hy=.66,cb=16,hl=8,px=-.02,py=.02,pz=.40,az=0,el=86,qz=.50,lx=.20,lz=.12,rx=-.20,rz=-.20)
LOW=.98
def top(k,drop=.52,**q): h=(LOW+1.36)*k; d=dict(g=0,k=k,hz=.48,hy=h+drop+.09,lh=h,rh=h,lx=.055,rx=-.055,lz=.52,rz=.46,lr=14,rr=-30); d.update(q); return d
ju=K(.33,p0,g=0,hy=1.95,hz=.25,lh=1.55,rh=1.35,lz=.30,rz=.10,cb=10,hl=10,ax=.42,ay=.15,af=.25,lx=.14,rx=-.14)
on=K(.45,ju,**top(1.,.40),cb=24,hl=14,ax=.50,ay=-.12,af=.20)
up=K(.80,on,**top(1.62,.66),cb=2,hl=2,ax=.58,ay=.06,af=.02)
of=K(1.00,hy=4.75,hz=.50,cb=-20,hl=-12,px=-.04,py=.34,pz=.04,az=0,el=122,k=1.25,g=1,lh=4.15,rh=3.95,lx=.16,rx=-.16,lz=.30,rz=.10)
hit=K(1.25,hy=.50,hz=.55,cb=42,hl=26,px=-.02,py=-.36,pz=.44,az=0,el=-22,k=1.35,lx=.30,lz=.86,rx=-.30,rz=.26,rr=-40,lr=10)
B["pillar"]=(1.95,1.25,0.,[K(0),p0,ju,on,K(.58,on,**top(1.2,.42),cb=22,hl=12),up,K(.88,up,**top(1.62,.50),cb=14,hl=10),K(.95,of,hy=4.45,g=.9,k=1.45,el=100,lh=3.75,rh=3.6),of,K(1.13,of,hy=2.9,el=95,cb=0,hl=0,lh=2.25,rh=2.1,k=1.3),hit,K(1.31,hit,hy=.47,el=-24),K(1.58,hit,hy=.49,k=1.3),K(1.95,hz=.50,lz=.66,rz=.34,qz=.95)])
# ---- the sweep: two whole turns, the second wider and rising
w=K(.18,hr=52,cy=36,hy=.62,cb=16,hl=8,px=.12,py=-.22,pz=.26,az=134,el=-5,lx=.22,lz=.10,rx=-.22,rz=-.10)
def rnd(t,d,el=-4,hy=.58,k=1.,**q):
    r=np.radians(d); f=lambda x,z:(x*np.cos(r)+z*np.sin(r),-x*np.sin(r)+z*np.cos(r)); l,m=f(.27,.24),f(-.27,-.24); return K(t,w,hr=d,cy=-36,az=d-62,el=el,px=-.08,pz=.42,py=-.26+max(0,el)*.008,hy=hy,cb=16,k=k,lx=l[0],lz=l[1],lr=d+12,rx=m[0],rz=m[1],rr=d-35,**q)
B["whirl"]=(1.35,.42,0.,[K(0),w,rnd(.27,-40,rh=.10,k=1.2),rnd(.35,-150,lh=.10,k=1.35),rnd(.43,-260,rh=.10,k=1.35),rnd(.51,-370,lh=.1,k=1.35),rnd(.61,-490,el=4,hy=.70,rh=.14,k=1.5),rnd(.71,-610,el=10,hy=.80,lh=.14,k=1.6),rnd(.80,-690,el=14,hy=.74,k=1.6),K(.98,rnd(.98,-733,el=12,hy=.62,k=1.45),az=-824,cy=-46),K(1.35,hr=-720,az=-685,lr=-708,rr=-755)])
# ---- three thrusts, the last with all of him behind it
def th(t,out,**q):
    a=dict(hr=-62,cy=-22,hy=.68,hz=-.10,cb=4,hl=0,px=-.20,py=-.10,pz=-.02,az=3,el=0,lx=.14,lz=.20,rx=-.20,rz=-.30,rr=-60); z=dict(hr=-36,cy=4,hy=.63,hz=.10,cb=12,hl=8,px=-.05,py=-.04,pz=.48,az=0,el=1,lx=.16,lz=.42,lr=4,rx=-.20,rz=-.36,rr=-60)
    return K(t,**{**(z if out else a),**q})
B["thrust"]=(1.10,.62,.95,[K(0),th(.13,0),th(.22,1,az=5,el=9),th(.30,0,hz=.0,lz=.36),th(.38,1,az=-5,el=-9,hz=.14),th(.50,0,hz=-.12,hy=.62,lh=.10,hr=-72,cy=-28,pz=-.08),th(.62,1,hz=.26,hy=.56,pz=.54,hr=-26,cy=8,cb=16,hl=14,lz=.68,rz=-.50,rh=.04,k=1.45),th(.80,1,hz=.26,hy=.55,pz=.53,hr=-26,cy=8,cb=16,hl=14,lz=.68,rz=-.50,k=1.4),K(1.10)])
# ---- the heavens' pillar: up he goes, it grows to its true height, and falls
u=K(.28,hy=.50,cb=28,hl=16,px=-.04,py=-.36,pz=.30,az=0,el=-24,lx=.24,lz=.06,rx=-.24,rz=-.06,rr=-12)
a=K(.72,hy=2.7,hz=.1,cb=-16,hl=-10,px=-.04,py=.36,pz=.06,az=0,el=96,k=2.2,lh=2.12,rh=1.90,lx=.20,rx=-.20,lz=-.02,rz=-.20)
t_=K(1.22,a,hy=3.0,el=112,k=3.4,cb=-24,hl=-14,lh=2.42,rh=2.2,lz=-.12,rz=-.30)
h=K(1.55,hy=.50,hz=.20,cb=44,hl=26,px=-.02,py=-.34,pz=.46,az=0,el=-8,k=3.4,lx=.34,lz=.52,rx=-.34,rz=-.14,rr=-45,lr=10)
B["heaven"]=(2.45,1.55,0.,[K(0),u,K(.50,a,hy=1.9,el=60,k=1.3,lh=1.3,rh=1.15,py=.14,pz=.28,cb=-2),a,K(1.0,a,hy=3.0,el=106,k=3.2,cb=-20,hl=-12,lh=2.45,rh=2.2),t_,K(1.40,t_,hy=2.2,el=62,pz=.34,py=.30,cb=10,hl=6,lh=1.55,rh=1.4,k=3.4),h,K(1.62,h,hy=.47,el=-9),K(1.95,h,hy=.48),K(2.2,h,k=1.5,hy=.60,cb=26,hl=14),K(2.45,hz=.15,lz=.31,rz=-.01)])
# ---- the staff struck on the ground before him, and it grows
g_=K(.24,hy=.82,cb=-8,hl=-4,px=-.06,py=.20,pz=.34,az=0,el=88,lh=.18,lx=.20,lz=.30)
s_=K(.38,hy=.66,cb=14,hl=6,px=-.06,py=-.16,pz=.42,az=0,el=89,lx=.26,lz=.34,rx=-.26,rz=-.18)
B["plant"]=(1.0,.38,0.,[K(0),g_,s_,K(.46,s_,hy=.64),K(.70,s_,hy=.66),K(1.0)])
base=frame
def whole(p,mem):
    P,e,m,Tt=base(p,mem); g=float(np.clip(p["g"],0,1)); i=nm["pole"]; k=p["k"]
    if g<1:
        Q=copy(P); W=world(Q); C=W[nm["spine_03"]][:3,3]+np.array([0,.20,0]); F=Ry(p["hr"]+p["cy"])
        for s,sd in(("_l",1),("_r",-1)):
            H=W[nm["hand"+s]][:3,:3]/np.linalg.norm(W[nm["hand"+s]][:3,:3],axis=0); at=C+F@np.array([sd*(p["ax"]+.12),p["ay"],p["af"]]); el=W[nm["lowerarm"+s]][:3,3]; reach(Q,s,at,H,F@np.array([sd*.5,-.8,-.3]))
            X=world(Q); ha=X[nm["hand"+s]]; fo=unit(ha[:3,3]-X[nm["lowerarm"+s]][:3,3]); hn=X[nm["middle_01"+s]][:3,3]-ha[:3,3]; Q[nm["hand"+s]][1]=Ro.from_matrix(X[par[nm["hand"+s]]][:3,:3].T@aim(hn,fo)@(ha[:3,:3]/np.linalg.norm(ha[:3,:3],axis=0))).as_quat()
            for n in nm:
                if n.endswith(s) and n.split("_")[0] in("index","middle","ring","pinky","thumb") and s=="_l": Q[nm[n]][1]=idle[nm[n]][1]
        V=np.eye(4); V[:3,3]=[p["qx"],LOW*k+p["qy"],p["qz"]]; e_=g*g*(3-2*g); P=mix(Q,P,e_); S=np.eye(4)
        kk=(Ro.from_matrix(V[:3,:3]).inv()*Ro.from_matrix(Tt[:3,:3])).as_rotvec(); S[:3,:3]=V[:3,:3]@Ro.from_rotvec(kk*e_).as_matrix(); S[:3,3]=V[:3,3]*(1-e_)+Tt[:3,3]*e_; Tt=S; W=world(P); X=np.linalg.inv(W[par[i]])@Tt; P[i][0]=X[:3,3]; P[i][1]=Ro.from_matrix(X[:3,:3]/np.linalg.norm(X[:3,:3],axis=0)).as_quat()
    P[i]=list(P[i]); P[i][2]=np.array([1+(k-1)*.35,k,1+(k-1)*.35]); return P,e,m,Tt
OUTC={}
for name,(length,hit_,way,ks) in B.items():
    tr=track(ks); mem={}; fr=[]; E=[]; Mi=[]; n=int(round(length*FPS)); [whole({q:float(c(0)) for q,c in tr.items()},mem) for _ in range(14)]
    for f in range(n+1):
        t=f/FPS; p={q:float(c(t)) for q,c in tr.items()}; mem["spin"]=float(tr["hr"](t,1)); P,e,m,Tt=whole(p,mem)
        if way: z=float(np.clip((t-hit_*.2)/(hit_*.8+.03),0,1)); i=nm["pelvis"]; up=world(P)[par[i]]; P[i][0]=P[i][0]+up[:3,:3].T@np.array([0,0,way*z*z*(3-2*z)]); Tt=Tt.copy(); Tt[2,3]+=way*z*z*(3-2*z)
        fr.append((P,Tt)); E.append(e); Mi.append(m)
    OUTC[name]=(length,hit_,way,fr); print(name,n+1,"arm short",round(max(E),3),"at",round(np.argmax(E)/FPS,2),"leg short",round(max(Mi),3),"at",round(np.argmax(Mi)/FPS,2))
def put(OUT,clips,thick=()):
    """writes the clips into the whole model; those in `thick` carry the staff's size too"""
    import textwrap; g=globals(); src=textwrap.dedent(WRITE).replace('(1,"rotation","VEC4")):','(1,"rotation","VEC4"))+(((2,"scale","VEC3"),) if name in THICK and N[i].get("name")=="pole" else ()):').replace("if k: ","if k==1: "); g["THICK"]=thick; exec(src,g)
    for name,F in clips.items(): write(name,F)
    while len(blob)%4: blob.append(0)
    J["buffers"]=[{"byteLength":len(blob)}]; js=json.dumps(J,separators=(",",":")).encode(); js+=b" "*(-len(js)%4); open(OUT,"wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+bytes(blob)); print("wrote",OUT)
if OUT!="x": CRW=dict(__name__="c"); sys.argv=["crawl.py",IN]; exec(open("C:/Work/GAME/prototype3d/tools/blows/crawl.py").read(),CRW); put(OUT,{**{n_:[q[0] for q in v[3]] for n_,v in OUTC.items()},"crawl":CRW["CR"]},tuple(OUTC))
