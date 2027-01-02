"""The crawl: flat on his belly, one knee drawn up beside him while the other leg pushes, and the arm across from it pulls.
crawl.py IN.glb : exec'd or run; gives CR, the frames of one round at 60 a second. What is on the ground stays there while he goes over it at SPEED."""
import sys
IN=sys.argv[1]; sys.argv=["blows.py",IN,"x"]; __file__="C:/Work/GAME/prototype3d/tools/blows/blows.py"; s__=open(__file__).read(); exec(s__[:s__.index("def frame(p,mem)")])
SPEED=.9/1.12; ROUND=1.2; flat,_=pose(clip["prone"],0)
WP=world(flat); print("prone: hips",WP[nm["pelvis"]][:3,3].round(2),"chest",WP[nm["spine_03"]][:3,3].round(2),"head",WP[nm["head"]][:3,3].round(2),"hands",WP[nm["hand_r"]][:3,3].round(2),WP[nm["hand_l"]][:3,3].round(2),"feet",WP[nm["foot_r"]][:3,3].round(2),"pole",WP[nm["pole"]][:3,1].round(2),"legs",round(LEG,2),"arm",round(ARM,2))
def part(ph,lo,hi,share):
    """where a hand or a knee is: back over the ground at his speed for `share` of the round, then forward through the air. Returns place along him and lift"""
    ph%=1.
    if ph<share: return hi+(lo-hi)*ph/share,0.
    k=(ph-share)/(1-share); e=k*k*(3-2*k); return lo+(hi-lo)*e,np.sin(np.pi*k)
def limb(P,names,at,out,l=None):
    W=world(P); A,Bb,C=(W[nm[q]] for q in names); pa,pb,pc=A[:3,3],Bb[:3,3],C[:3,3]; l1,l2=np.linalg.norm(pb-pa),np.linalg.norm(pc-pb); d=at-pa; r=np.clip(np.linalg.norm(d),.2,(l1+l2)*.995); d=unit(d); out=np.array(out,float); be=unit(out-d*(out@d)); x=(l1*l1-l2*l2+r*r)/(2*r); kn=pa+d*x+be*np.sqrt(max(0,l1*l1-x*x))
    Ra=aim(pb-pa,kn-pa)@A[:3,:3]; k=Ra@A[:3,:3].T; Rb=aim(k@(pc-pb),pa+d*r-kn)@k@Bb[:3,:3]; up=W[par[nm[names[0]]]][:3,:3]; q=lambda m:Ro.from_matrix(m).as_quat(); P[nm[names[0]]][1]=q(up.T@Ra); P[nm[names[1]]][1]=q(Ra.T@Rb); return Rb,np.linalg.norm(at-pa)-(l1+l2),kn
def crawl(u):
    P=copy(flat); s=2*np.pi*u; sway=np.cos(s-.5)                     # +1: his left knee is up, his right arm ahead
    i=nm["pelvis"]; turn(P,"pelvis",(0,0,1),-9*sway); turn(P,"pelvis",(0,1,0),-7*sway)
    for n in("spine_01","spine_02","spine_03"): turn(P,n,(0,0,1),6*sway); turn(P,n,(0,1,0),5.5*sway); turn(P,n,(1,0,0),-3)
    turn(P,"head",(0,1,0),-6*sway); turn(P,"head",(0,0,1),-5*sway); P[i][0]=np.array(P[i][0],float); W=world(P); up=W[par[i]][:3,:3]
    P[i][0]=P[i][0]+up.T@np.array([.03*sway,.085+.012*np.cos(2*s),0]); W=world(P); hip=W[nm["pelvis"]][:3,3]; ch=W[nm["spine_03"]][:3,3]; miss=0
    for sd,q,ph in((1,"_l",u),(-1,"_r",u+.5)):
        step=SPEED*ROUND; z,l=part(ph+.0,-.86,-.86+step*.56,.56)
        k=(z+.86)/(step*.56); at=np.array([sd*(.15+.17*k),.12+.05*l,hip[2]+z]); Rb,e,kn=limb(P,["thigh"+q,"calf"+q,"foot"+q],at,(sd*1.,-.12 ,.35)); miss=max(miss,e)
        W=world(P); f=nm["foot"+q]; v=(W[nm["ball"+q]]-W[f])[:3,3]; to=(sd*(.25+.55*k),-.62+.3*l,-.55+.25*k); P[f][1]=Ro.from_matrix(W[par[f]][:3,:3].T@aim(v,to)@W[f][:3,:3]).as_quat()
    ST=[]
    for sd,q,ph in((1,"_l",u+.5),(-1,"_r",u)):                                        # the arm goes with the other side's knee
        z,l=part(ph,.03,.03+SPEED*ROUND*.56,.56); W=world(P); H=W[nm["hand"+q]][:3,:3].copy(); H/=np.linalg.norm(H,axis=0)
        at=np.array([sd*(.34 if sd>0 else .42)-sd*.10*np.clip((z-.3)/.4,0,1),.075+.07*l+(0 if sd>0 else .01),ch[2]+z]); reach(P,q,at,H,(sd*1.,-.25,-.2)); miss=max(miss,np.linalg.norm(at-world(P)[nm["hand"+q]][:3,3]))
    W=world(P); i=nm["pole"]; T=W[i].copy(); o=np.linalg.norm(T[:3,:3],axis=0); ax=unit(np.array([.10,.0,1.])); R=aim(T[:3,1],ax)@(T[:3,:3]/o); dr=aim(T[:3,1],ax)            # the staff slides along beside him; the fist turns with it
    h=nm["hand_r"]; Hn=dr@W[h][:3,:3]; P[h][1]=Ro.from_matrix(W[par[h]][:3,:3].T@(Hn/np.linalg.norm(Hn,axis=0))).as_quat()
    X=points(P); low=X[:,1].min(); return P,miss,low
n=int(round(ROUND*FPS)); CR=[]; Ms=[]; Lo=[]
for f in range(n+1): P,m,lo=crawl((f%n)/n); CR.append(P); Ms.append(m); Lo.append(lo)
print("crawl",n+1,"frames; short by",round(max(Ms),3),"lowest",round(min(Lo),3),round(max(Lo),3))
