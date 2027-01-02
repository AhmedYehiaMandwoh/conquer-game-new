"""The swords he can find: sword_2, a straight steel one, and sword_3, broad dark steel inlaid with gold. swords.py OUTDIR
Shape and pictures are made here from numbers alone: our own. y along the blade, x across its edges, the fist at 0."""
import sys,json,struct,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates
OUT=sys.argv[1]; W,H=1024,2048
rng=np.random.default_rng(4)
def noise(h,w,sx,sy,seed):
    n=blur(np.random.default_rng(seed).standard_normal((h,w)),(sy,sx),mode="wrap"); return n/n.std()
# the sheet: blade 0..512 wide, full height; grip, guard and pommel beside it
AREA={"blade":(0,0,512,2048),"grip":(512,0,1024,1024),"gold":(512,1024,1024,2048)}
class Mesh:
    def __init__(s): s.v,s.n,s.t,s.f=[],[],[],[]
    def grid(s,P,area,closed=True,smooth=True,urep=1.,vr=(0,1)):
        """P[rings,points,3]"""
        P=np.asarray(P,float); R,N=P.shape[:2]
        if closed: P=np.concatenate([P,P[:,:1]],1); N+=1
        du=np.gradient(P,axis=1); 
        if closed: du[:,0]=du[:,-1]=(P[:,1]-P[:,-2])/2
        dv=np.gradient(P,axis=0); n=np.cross(du,dv); l=np.linalg.norm(n,axis=2,keepdims=True); n=n/np.maximum(l,1e-12)
        c=P.mean(1,keepdims=True); 
        if ((P-c)*n).sum()<0: n=-n; flip=True
        else: flip=False
        x0,y0,x1,y1=AREA[area]; m=6
        u=np.linspace(0,1,N)[None].repeat(R,0)*urep%1.0001; v=np.linspace(vr[0],vr[1],R)[:,None].repeat(N,1)
        T=np.stack([(x0+m+u*(x1-x0-2*m))/W,(y0+m+v*(y1-y0-2*m))/H],2); o=sum(len(q) for q in s.v)
        s.v.append(P.reshape(-1,3)); s.n.append(n.reshape(-1,3)); s.t.append(T.reshape(-1,2)); i=np.arange(R-1)[:,None]*N+np.arange(N-1)[None]; i=i.ravel()+o
        q=np.stack([i,i+1,i+N+1, i,i+N+1,i+N],1).reshape(-1,3); s.f.append(q[:,::-1] if not flip else q)
def fix(m):
    V=np.concatenate(m.v); Nn=np.concatenate(m.n); F=np.concatenate(m.f); a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; w=(np.cross(b-a,c-a)*(Nn[F[:,0]]+Nn[F[:,1]]+Nn[F[:,2]])).sum(1)<0
    F[w]=F[w][:,::-1]; ok=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10; return V,Nn,np.concatenate(m.t),F[ok]
ring=lambda y,rx,rz,p=2.,n=28,cx=0,cz=0:np.array([(cx+rx*np.sign(np.cos(a))*abs(np.cos(a))**(2/p),y,cz+rz*np.sign(np.sin(a))*abs(np.sin(a))**(2/p)) for a in np.linspace(0,2*np.pi,n,endpoint=False)])
def blade(m,y0,y1,wide,thick,fuller,tip):
    """two faces, each from edge to edge: bevel, flat, groove, flat, bevel. The edges stay sharp because each face has its own points."""
    Y=np.concatenate([np.linspace(y0,y1-tip,60),np.linspace(y1-tip,y1,34)[1:]]); U=np.array([0,.02,.17,.19,.34,.38,.44,.5,.56,.62,.66,.81,.83,.98,1.])
    for sd in(1,-1):
        P=[]
        for y in Y:
            w=wide((y-y0)/(y1-y0)); k=np.clip((y1-y)/tip,0,1); w*=np.sqrt(max(0,1-(1-k)**2.2)) if k<1 else 1; th=thick*(1-.45*(y-y0)/(y1-y0))*min(1,.25+k); g=fuller*np.clip((y1-tip*1.5-y)/.08,0,1)
            z=np.where((U<.18)|(U>.82),np.minimum(U,1-U)/.18,1.)*th; z=z+np.where((U>.18)&(U<.82),.12*th*(1-abs(U-.5)/.32),0)-g*np.where((U>.36)&(U<.64),1,0)
            P.append(np.stack([(U-.5)*2*w,np.full(len(U),y),sd*np.maximum(z,0)],1))
        o=len(m.v); m.grid(P,"blade",closed=False,vr=(1,0)); n=m.n[o].reshape(len(Y),len(U),3); n[...]=n*np.sign((n[...,2:3]*sd).sum()); m.n[o]=n.reshape(-1,3)
def wing(m,y,span,rise,r,curl):
    """the guard's two arms: they sweep up towards the blade and roll in at their ends"""
    for sd in(1,-1):
        t=np.linspace(0,1,40); a=t**2.4*curl; X=np.cumsum(np.cos(a))*span/40; Yy=np.cumsum(np.sin(a))*span/40+rise*t**2; P=[]
        for i in range(40):
            d=np.array([np.gradient(X)[i],np.gradient(Yy)[i]]); d/=np.linalg.norm(d); q=r*(1-.45*t[i])*(1+.35*np.exp(-((t[i]-.97)/.05)**2)); c=np.linspace(0,2*np.pi,18,endpoint=False)
            P.append([(sd*(X[i]-d[1]*q*1.25*np.cos(g)),y+Yy[i]+d[0]*q*1.25*np.cos(g),q*.85*np.sin(g)) for g in c])
        P.append([(sd*X[-1]+0*g,y+Yy[-1],0) for g in c]); m.grid(P,"gold",vr=(.05,.45))
def sword(k):
    m=Mesh()
    if k==2:
        blade(m,.085,.93,lambda s:.0275-.006*s,.0062,.0022,.10)
        wing(m,.078,.085,.012,.0125,1.2); m.grid([ring(y,a,b_,2.6) for y,a,b_ in((.056,.001,.001),(.056,.021,.017),(.064,.027,.020),(.078,.033,.022),(.092,.033,.018),(.104,.029,.0125),(.112,.020,.009),(.118,.004,.006))],"gold",vr=(.5,.72))
        m.grid([ring(y,a*1.08,a*.84) for y,a in zip(np.linspace(-.155,.060,50),.0150+.0022*np.cos(np.linspace(-1.6,1.9,50)))],"grip")
        m.grid([ring(y,a,a*.8) for y,a in((-.150,.016),(-.156,.0195),(-.164,.019),(-.170,.015),(-.178,.021),(-.192,.0265),(-.206,.026),(-.216,.019),(-.221,.009),(-.222,.0005))],"gold",vr=(.75,.98))
    else:
        blade(m,.095,1.02,lambda s:.036+.013*np.exp(-((s-.70)/.20)**2)-.004*np.exp(-((s-.25)/.15)**2),.0080,.0030,.17)
        wing(m,.084,.115,.030,.0170,2.3); wing(m,.070,.060,-.030,.0115,-2.0)
        m.grid([ring(y,a,b_,2.8) for y,a,b_ in((.056,.001,.001),(.056,.024,.020),(.066,.032,.025),(.082,.042,.028),(.100,.043,.024),(.118,.040,.0165),(.134,.030,.0125),(.150,.014,.010),(.158,.002,.007))],"gold",vr=(.5,.72))
        m.grid([ring(y,a*1.08,a*.86) for y,a in zip(np.linspace(-.175,.062,56),.0162+.0024*np.cos(np.linspace(-1.6,1.9,56)))],"grip")
        m.grid([ring(y,a,a*.82) for y,a in((-.168,.017),(-.175,.022),(-.184,.0215),(-.190,.017),(-.198,.025),(-.214,.033),(-.232,.0335),(-.246,.026),(-.254,.015),(-.262,.0085),(-.270,.0005))],"gold",vr=(.75,.98))
        t=np.linspace(0,2*np.pi,30); P=[[((.0195+.0042*np.cos(g))*np.cos(a),-.283+(.0195+.0042*np.cos(g))*np.sin(a),.0042*np.sin(g)) for g in np.linspace(0,2*np.pi,10,endpoint=False)] for a in t]; m.grid(P,"gold",vr=(.1,.4))
        for i in(1,2):
            pass
    return m
def paint(k):
    A=np.zeros((H,W,3)); R=np.zeros((H,W)); M=np.zeros((H,W)); Gl=np.zeros((H,W)); Z=np.zeros((H,W))
    def put(area,a,r,m,z,g=0.):
        x0,y0,x1,y1=AREA[area]; A[y0:y1,x0:x1]=a; R[y0:y1,x0:x1]=r; M[y0:y1,x0:x1]=m; Z[y0:y1,x0:x1]=z; Gl[y0:y1,x0:x1]=g
    # the blade: folded steel, a pale tempered edge with a wavy border, fine lengthwise grinding, nicks and old stains
    h,w=2048,512; y,x=np.mgrid[0:h,0:w]; u=x/w; e=np.minimum(u,1-u)
    wa=noise(h,w,26,60,1)*22; wb=noise(h,w,40,90,2)*34; lay=np.sin((x+wa)*.20+wb*.10+np.sin(y*.012+wa*.05)*2.2); lay=.5+.5*lay
    line=.155+.018*np.sin(y*.045+noise(h,w,80,30,3)*.9)+.006*noise(h,w,30,9,4); hard=1/(1+np.exp((e-line)/.007)); grind=noise(h,w,.7,60,5); stain=np.clip(noise(h,w,34,60,6)*.5+noise(h,w,7,10,7)*.35-.55,0,1.2)
    pit=np.clip(noise(h,w,2.2,2.6,8)-2.1,0,1); scr=np.zeros((h,w))
    for _ in range(120):
        x0,y0,l,s=rng.integers(0,w),rng.integers(0,h),rng.integers(30,190),rng.uniform(-.8,.8); i=np.arange(l); xx=np.clip(x0+i*s,0,w-1).astype(int); yy=np.clip(y0+i,0,h-1).astype(int); scr[yy,xx]=rng.uniform(.3,1)
    scr=blur(scr,.7)*1.6
    if k==2: c=np.array([.56,.58,.61])[None,None]*(1+.10*(lay-.5)[...,None]+.03*grind[...,None]); ed=np.array([.80,.82,.84]); dirt=np.array([.23,.17,.12]); st=.75
    else: c=np.array([.155,.165,.195])[None,None]*(1+.95*(lay-.35)[...,None]+.05*grind[...,None]); ed=np.array([.74,.77,.82]); dirt=np.array([.06,.05,.05]); st=.35
    c=c*(1-hard[...,None])+ed*(1+.03*grind[...,None])*hard[...,None]; c=c*(1-np.clip(stain*st,0,.8)[...,None])+dirt*np.clip(stain*st,0,.8)[...,None]; c=c+scr[...,None]*.22; c*=1-.55*pit[...,None]
    base=np.clip((y-h*.90)/(h*.10),0,1); c=c*(1-.45*base[...,None])
    r=.30+.05*lay-.10*hard+.35*np.clip(stain*st,0,1)+.12*scr+.02*grind; m=np.ones((h,w))*(1-.55*np.clip(stain*st,0,1)); z=.25*lay-.8*pit-.6*scr+.05*grind; g=np.zeros((h,w))
    gr=(abs(u-.5)<.135); ao=np.exp(-((abs(u-.5)-.135)/.012)**2); c=c*(1-.55*ao[...,None])*(1-.16*gr[...,None])
    if k==3:                                                  # clouds and a running wave, let into the groove in gold
        s=(h-y)/95.; amp=.070*np.sin(s*np.pi); d=abs((u-.5)-amp*.9); stem=np.exp(-(d/.010)**4); q=(s*1.%1)-.5; n_=np.floor(s); sg=np.where(n_%2<1,1,-1); cx=.5-sg*.045; rr=np.hypot((u-cx)*512,(q)*95)/19; th=np.arctan2(q*95,(u-cx)*512*sg); sp=np.exp(-((rr-((th/(2*np.pi))%1)-.25)/.16)**2)*(rr<1.35)+np.exp(-((rr-((th/(2*np.pi))%1)+.75-.02)/.16)**2)*(rr<1.2)
        on=np.clip(np.maximum(stem,sp),0,1)*(y>h*.20)*(y<h*.93)*gr; on=blur(on,.8); go=np.array([.86,.62,.24])*(1+.06*grind[...,None]); c=c*(1-on[...,None])+go*on[...,None]; r=r*(1-on)+.26*on; m=m*(1-on)+on; z=z+on*1.6; g=on
    put("blade",c,r,m,z,g)
    # cast metal: clouds in relief, dark in the deep of it, bright where hands and straps rubbed
    h,w=1024,512; y,x=np.mgrid[0:h,0:w]; ro=np.floor(y/42.667); px=((x/64.+.5*(ro%2))%1-.5)*64; py=(y%42.667); d1=np.hypot(px,py+10)-46; d2=np.hypot(px,py+10)-38
    band=np.exp(-(np.abs(((y/1024.)*6)%1-.5)/.42)**12); cut=np.maximum(np.exp(-(d1/2.2)**2),.7*np.exp(-(d2/1.5)**2))*(px**2<32**2)*band; rim_=np.exp(-((np.abs(((y/1024.)*6)%1-.5)-.44)/.025)**2)
    re=blur(-cut+.5*rim_,.8); ham=noise(h,w,16,16,11); hi=np.clip(1-cut*.95+.06*ham,0,1); wear=np.clip(hi*(.86+.10*noise(h,w,26,26,12))-.45*np.clip(noise(h,w,9,9,17)-1.1,0,1),0,1)
    gc,dk=(np.array([.60,.44,.22]),np.array([.13,.09,.05])) if k==2 else (np.array([.88,.63,.25]),np.array([.16,.085,.03])); c=dk+(gc-dk)*(.18+.82*wear[...,None])+.03*noise(h,w,1,1,13)[...,None]; put("gold",c,.56-.28*wear,.45+.55*wear,re*3.0+ham*.9)
    # the grip: a flat cord wound both ways over skin, leaving diamonds
    u=x/w; v=y/h; n1=(u*2+v*11)%1; n2=(-u*2+v*11)%1; b1=np.clip(1-abs(n1-.5)/.34,0,1); b2=np.clip(1-abs(n2-.5)/.34,0,1); over=((np.floor(u*2+v*11)+np.floor(-u*2+v*11))%2)<1; cord=np.maximum(b1**.45*(1+.25*over),b2**.45*(1+.25*~over)); cc=(cord>.25)
    tw=np.sin(((u*2+v*11)*over+(-u*2+v*11)*~over)*2*np.pi*6)*.5+.5; col,skin=((np.array([.27,.155,.085]),np.array([.50,.44,.34])) if k==2 else (np.array([.46,.035,.03]),np.array([.10,.08,.08]))); c=np.where(cc[...,None],col*(.55+.6*np.clip(cord,0,1)[...,None])*(.82+.25*tw[...,None]),skin*(.55+.12*noise(h,w,3,3,15)[...,None])); c*=(1+.10*noise(h,w,30,30,16)[...,None]); put("grip",c,np.where(cc,.78,.62),0,np.where(cc,cord*6+tw*.5,0))
    gy,gx=np.gradient(blur(Z,.6)); n=np.stack([-gx*.9,gy*.9,np.ones_like(gx)],2); n/=np.linalg.norm(n,axis=2,keepdims=True)
    im=lambda q:Image.fromarray((np.clip(q,0,1)*255).astype(np.uint8))
    im(np.clip(A,0,1)).save(f"{OUT}/sword{k}_albedo.png"); im(n*.5+.5).save(f"{OUT}/sword{k}_normal.png"); im(np.stack([R,M,Gl],2)).save(f"{OUT}/sword{k}_rmg.png")
def write(k):
    V,Nn,T,F=fix(sword(k)); parts=[(V.astype("<f4"),5126,"VEC3"),(Nn.astype("<f4"),5126,"VEC3"),(T.astype("<f4"),5126,"VEC2"),(F.astype("<u4").ravel(),5125,"SCALAR")]; blob=b""; vw=[]; ac=[]
    for a,ct,kd in parts:
        vw.append({"buffer":0,"byteOffset":len(blob),"byteLength":a.nbytes}); blob+=a.tobytes(); q={"bufferView":len(vw)-1,"componentType":ct,"count":len(a),"type":kd}
        if len(ac)==0: q["min"],q["max"]=a.min(0).tolist(),a.max(0).tolist()
        ac.append(q)
    J={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"name":"sword_%d"%k,"mesh":0}],"materials":[{"name":"x_sword%d"%k}],"meshes":[{"name":"sword_%d"%k,"primitives":[{"attributes":{"POSITION":0,"NORMAL":1,"TEXCOORD_0":2},"indices":3,"material":0}]}],"accessors":ac,"bufferViews":vw,"buffers":[{"byteLength":len(blob)}]}
    js=json.dumps(J).encode(); js+=b" "*(-len(js)%4); open(f"{OUT}/sword_{k}.glb","wb").write(struct.pack("<4sII",b"glTF",2,28+len(js)+len(blob))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(blob),0x004E4942)+blob); print("sword",k,"points",len(V),"faces",len(F),"y",V[:,1].min(),V[:,1].max())
for k in(2,3): write(k); paint(k)
def icon(k):
    """its picture for the bag, seen from the front with the point up and to the right"""
    V,Nn,T,F=fix(sword(k)); tex=[np.asarray(Image.open(f"{OUT}/sword{k}_{n}.png").convert("RGB"),float)/255 for n in("albedo","rmg")]; r=np.random.default_rng(1); a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); q=r.choice(len(F),3_000_000,p=a/a.sum()); u=r.random((len(q),2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1)
    P,N_,t=((w[...,None]*x[F[q]]).sum(1) for x in(V,Nn,T)); N_/=np.linalg.norm(N_,axis=1,keepdims=True); S=384; c_,s_=np.cos(-.80),np.sin(-.80); X=np.c_[(P[:,0]*1.9*c_-(P[:,1]-.38)*s_),(P[:,0]*1.9*s_+(P[:,1]-.38)*c_)]; px=(X[:,0]*S*.98+S/2).astype(int); py=(S/2-X[:,1]*S*.98).astype(int); ok=(px>=0)&(px<S)&(py>=0)&(py<S)&(N_[:,2]>-.2); o=np.nonzero(ok)[0]; o=o[np.argsort(P[o,2])]
    ti=lambda m:m[np.clip((t[o,1]*H).astype(int),0,H-1),np.clip((t[o,0]*W).astype(int),0,W-1)]; al,rm=ti(tex[0]),ti(tex[1]); L=np.array([-.35,.45,.82]); df=np.clip(N_[o]@L,0,1); sp=np.clip(N_[o]@np.array([-.2,.25,.95]),0,1)**18; c=al*(.35+.95*df[:,None])+(al*.5+.25)*rm[:,1:2]*sp[:,None]*.9; im=np.zeros((S,S,4)); im[py[o],px[o],:3]=np.clip(c,0,1)**.85; im[py[o],px[o],3]=1
    Image.fromarray((im*255).astype(np.uint8)).resize((96,96),Image.LANCZOS).save(f"{OUT}/../ui/items/sword_{k}.png")
for k in(2,3): icon(k)
