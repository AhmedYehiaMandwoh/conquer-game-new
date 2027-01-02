# quake.py OUTDIR : broken ground seen from above (crack.png: dark clefts; ember.png: the light in them), soft dust, and the boom. All drawn here.
import sys,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
O=sys.argv[1]; r=np.random.default_rng(5); N=1024; c=N/2
def walk(d,g,x,y,a,w,l):
    while l>0 and w>.8:
        s=r.uniform(10,26); a+=r.normal(0,.28); u,v=x+np.cos(a)*s,y+np.sin(a)*s
        d.line((x,y,u,v),fill=255,width=max(1,int(w))); d.ellipse((u-w/2,v-w/2,u+w/2,v+w/2),fill=255); g.line((x,y,u,v),fill=255,width=max(1,int(w*.45)))
        if r.random()<.20: walk(d,g,u,v,a+r.choice((-1,1))*r.uniform(.5,1.1),w*.62,l*.55)
        x,y=u,v; l-=s; w*=.955
k=Image.new("L",(N,N)); e=Image.new("L",(N,N)); d,g=ImageDraw.Draw(k),ImageDraw.Draw(e)
n=15
for i in range(n): a=2*np.pi*i/n+r.normal(0,.14); walk(d,g,c+np.cos(a)*18,c+np.sin(a)*18,a,r.uniform(13,21),r.uniform(330,480))
for q,w in((95,9),(190,7),(300,5)):                                    # plates break across
    for a in np.arange(0,2*np.pi,.42):
        if r.random()<.75: b=a+r.uniform(.25,.42); p=[(c+np.cos(t)*q*(1+r.normal(0,.05)),c+np.sin(t)*q*(1+r.normal(0,.05))) for t in np.linspace(a,b,4)]; d.line(p,fill=255,width=w); g.line(p,fill=150,width=2)
yy,xx=np.mgrid[:N,:N]; R=np.hypot(xx-c,yy-c)/c; f=np.clip((1-R)/.25,0,1)
K=np.asarray(k.filter(ImageFilter.GaussianBlur(1.2)),float)/255; soot=np.asarray(k.filter(ImageFilter.GaussianBlur(16)),float)/255; A=np.clip(K*.97+soot*.55+.30*np.clip(1-R/.55,0,1)**1.5,0,1)*f
Image.fromarray((np.dstack([np.full((N,N),.055),np.full((N,N),.045),np.full((N,N),.04),A])*255).astype(np.uint8)).save(O+"/crack.png")
E_=np.clip(np.asarray(e.filter(ImageFilter.GaussianBlur(1.5)),float)/255*1.2+np.asarray(e.filter(ImageFilter.GaussianBlur(9)),float)/255*.7,0,1)*np.clip((1-R)/.5,0,1)
Image.fromarray((np.dstack([E_,E_**1.5*.42,E_**2.5*.10,E_])*255).astype(np.uint8)).save(O+"/ember.png")
fs=44100; t=np.arange(int(fs*1.9))/fs; z=r.normal(size=len(t)); lp=lambda x,h:sosfilt(butter(2,h,fs=fs,output="sos"),x)
ph=2*np.pi*np.cumsum(38+70*np.exp(-t*16))/fs; b=np.sin(ph)*np.exp(-t*3.6)*1.2+lp(z,170)*np.exp(-t*5)*3+lp(z,1900)*np.exp(-t*26)*1.1
for _ in range(38): p=int(fs*(.06+r.exponential(.32))); m=min(len(t)-p,2600) if p<len(t) else 0; b[p:p+m]+=lp(r.normal(size=m),r.uniform(700,2600))*np.exp(-np.arange(m)/fs*r.uniform(50,120))*r.uniform(.15,.5) if m>0 else 0
b=np.tanh(b*1.25)*np.clip((1.9-t)/.3,0,1); wavfile.write(O+"/quake.wav",fs,(b/abs(b).max()*.92*32767).astype(np.int16))
