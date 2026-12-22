# Refine each mask against the full-size photo and remove background colour spill from the edges.
import sys,os,time,numpy as np,cv2
from pymatting import estimate_foreground_ml
MAXH=4700
def gf(I,p,r,e):
    f=lambda a:cv2.blur(a,(2*r+1,2*r+1)); mI,mp=f(I),f(p); a=(f(I*p)-mI*mp)/(f(I*I)-mI*mI+e); b=mp-a*mI
    return (f(a)*I+f(b)).clip(0,1)
for f in sys.argv[1:]:
    t=time.time();i=os.path.basename(f)[:-4];z=np.load(f'mask/{i}.npz');x0,x1,y0,y1=z['box']
    c=cv2.imread(f)[y0:y1,x0:x1]; k=min(1,MAXH/c.shape[0])
    if k<1:c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    a=cv2.resize(z['a'],(c.shape[1],c.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,1)
    g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; r=max(6,c.shape[0]//500)
    q=gf(g,a,r,2e-4); band=cv2.GaussianBlur(((a>.02)&(a<.98)).astype(np.float32),(0,0),r)
    band=np.clip(band*3,0,1); a=q*band+a*(1-band); a=np.clip((a-.10)/.82,0,1)
    n,l,st,_=cv2.connectedComponentsWithStats((a>.3).astype(np.uint8)); j=1+st[1:,4].argmax()
    a*=cv2.dilate((l==j).astype(np.uint8),np.ones((2*r+1,)*2,np.uint8)).astype(np.float32)
    F=estimate_foreground_ml(c.astype(np.float32)/255,a.astype(np.float32))
    ys,xs=np.where(a>.1); s=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1]
    o=np.dstack([(F.clip(0,1)*255).round(),a*255]).astype(np.uint8)[s]
    cv2.imwrite(f'cut/{i}.png',o,[cv2.IMWRITE_PNG_COMPRESSION,1]);print(i,o.shape,round(time.time()-t),flush=True)
