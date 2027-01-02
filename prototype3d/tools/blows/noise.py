# noise.py OUT.png : tongues of fire, two tiling noises: red broad, green fine
import sys,numpy as np
from PIL import Image
r=np.random.default_rng(7);N=256
def f(lo,p):
    k=np.fft.fftfreq(N)*N; kx,ky=np.meshgrid(k,k); q=np.hypot(kx,ky); a=np.where((q>=lo),1/np.maximum(q,1)**p,0); x=np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(N,N)))*a)); return np.argsort(np.argsort(x.ravel())).reshape(N,N)/(N*N-1)
i=np.stack([f(3,1.9),f(9,1.7),np.zeros((N,N))],-1); Image.fromarray((i*255).astype('uint8')).save(sys.argv[1])
