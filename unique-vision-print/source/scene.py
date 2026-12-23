"""Raster scenes behind the vector artwork: light, depth and cut-out photos. Units are inches."""
import numpy as np, cv2, math
CUT={}
def cut(i):
    if i not in CUT: CUT[i]=cv2.cvtColor(cv2.imread(f"cut/{i}.png",-1),cv2.COLOR_BGRA2RGBA)
    return CUT[i]
def rgb(h): return np.array([int(h[i:i+2],16) for i in (1,3,5)],np.float32)
class Scene:
    def __init__(s,W,H,ppi,c0,c1):
        """c0 top-left colour, c1 bottom-right colour"""
        s.W,s.H,s.p=W,H,ppi; s.w,s.h=round(W*ppi),round(H*ppi); s.k=max(1,s.w//1400)
        s.lw,s.lh=s.w//s.k+2,s.h//s.k+2
        y,x=np.mgrid[0:s.lh,0:s.lw].astype(np.float32); s.X,s.Y=x*s.k/ppi,y*s.k/ppi
        t=((s.X/W)*.45+(s.Y/H)*.55)[...,None]; s.low=rgb(c0)*(1-t)+rgb(c1)*t; s.im=None
    def glow(s,cx,cy,rx,ry,col,a):
        d=((s.X-cx)/rx)**2+((s.Y-cy)/ry)**2; m=(a*np.exp(-d*1.6))[...,None]; s.low=s.low*(1-m)+rgb(col)*m; return s
    def vignette(s,a,col="#030D29"):
        d=((s.X/s.W-.5)*2)**2+((s.Y/s.H-.5)*2)**2; m=(np.clip((d-.7)/1.3,0,1)*a)[...,None]; s.low=s.low*(1-m)+rgb(col)*m; return s
    def start(s):
        s.im=cv2.resize(s.low,(s.lw*s.k,s.lh*s.k),interpolation=cv2.INTER_CUBIC)[:s.h,:s.w].astype(np.float32); s.low=None; return s
    def _mask(s,pts):
        q=np.array(pts,np.float64)*s.p; x0,y0=np.floor(q.min(0)).astype(int)-2; x1,y1=np.ceil(q.max(0)).astype(int)+3
        x0,y0,x1,y1=max(0,x0),max(0,y0),min(s.w,x1),min(s.h,y1)
        m=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillPoly(m,[np.round((q-[x0,y0])*16).astype(np.int32)],255,cv2.LINE_AA,4)
        return m.astype(np.float32)/255,(x0,y0,x1,y1)
    def poly(s,pts,col,a=1,a2=None,axis="y"):
        """Flat or fading plane: opacity runs a -> a2 along the axis."""
        m,(x0,y0,x1,y1)=s._mask(pts)
        if a2 is None: m*=a
        else:
            n=m.shape[0 if axis=="y" else 1]; r=np.linspace(a,a2,n,dtype=np.float32); m*=r[:,None] if axis=="y" else r[None]
        R=s.im[y0:y1,x0:x1]; m=m[...,None]; R*=1-m; R+=rgb(col)*m; return s
    def slant(s,x,w,col,a,a2=None,y0=0,y1=None,lean=.19):
        y1=s.H if y1 is None else y1; d=(y1-y0)*lean
        return s.poly([(x+d,y0),(x+w+d,y0),(x+w,y1),(x,y1)],col,a,a2)
    def ring(s,cx,cy,r,t,col,a,a0=0,a1=360):
        th=np.radians(np.linspace(a0,a1,400)); o=[(cx+r*math.cos(v),cy+r*math.sin(v)) for v in th]; i=[(cx+(r-t)*math.cos(v),cy+(r-t)*math.sin(v)) for v in th[::-1]]
        return s.poly(o+i,col,a)
    def dots(s,x,y,nx,ny,gap,r,col,a):
        for i in range(nx):
            for j in range(ny):
                f=a*(1-(i/nx+j/ny)/2); th=np.linspace(0,2*math.pi,24)
                s.poly([(x+i*gap+r*math.cos(v),y+j*gap+r*math.sin(v)) for v in th],col,f)
        return s
    def hexes(s,cx,cy,R,size,col,a):
        """Fine honeycomb that fades out from (cx, cy)."""
        dx,dy=size*3**.5,size*1.5; t=max(.035,size*.022)
        for j in range(-int(R/dy)-1,int(R/dy)+2):
            for i in range(-int(R/dx)-1,int(R/dx)+2):
                x,y=cx+(i+(j%2)/2)*dx,cy+j*dy; d=math.hypot(x-cx,y-cy)/R
                if d>=1 or x<-size or y<-size or x>s.W+size or y>s.H+size: continue
                P=[(x+size*math.sin(k*math.pi/3),y-size*math.cos(k*math.pi/3)) for k in range(6)]
                for k in (0,1,2):
                    (x0,y0),(x1,y1)=P[k],P[k+1]; n=math.hypot(x1-x0,y1-y0); u,v=-(y1-y0)/n*t/2,(x1-x0)/n*t/2
                    q=[(x0+u,y0+v),(x1+u,y1+v),(x1-u,y1-v),(x0-u,y0-v)]
                    if max(p[0] for p in q)<.1 or max(p[1] for p in q)<.1 or min(p[0] for p in q)>s.W-.1 or min(p[1] for p in q)>s.H-.1: continue
                    s.poly(q,col,a*(1-d)**1.3)
        return s
    def art(s,name,cx,cy,w,shadow=.5):
        """3D artwork centred on (cx, cy), w inches wide."""
        c=cut(name); h=w*c.shape[0]/c.shape[1]; return s.person(name,cx,cy-h/2,h,rim=0,shadow=shadow,bright=1,raw=True)
    def person(s,i,cx,top,h,fade=None,glow="#5FA0FF",rim=.55,shadow=.55,bright=1.04,raw=False):
        """h = height in inches of the whole cut-out; fade=(y0,y1) dissolves the figure into the scene."""
        c=cut(i); k=h*s.p/c.shape[0]; c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
        ch,cw=c.shape[:2]; X=round(cx*s.p-cw/2); Y=round(top*s.p); P=round(1.8*s.p)
        a=np.pad(c[...,3].astype(np.float32)/255,P); f=np.pad(c[...,:3].astype(np.float32),((P,P),(P,P),(0,0)),mode="edge"); X-=P; Y-=P
        x0,y0,x1,y1=max(0,X),max(0,Y),min(s.w,X+a.shape[1]),min(s.h,Y+a.shape[0]); sl=np.s_[y0-Y:y1-Y,x0-X:x1-X]
        fd=np.ones(a.shape[0],np.float32)
        if fade:
            v=(np.arange(a.shape[0])+Y)/s.p; t=np.clip((v-fade[0])/(fade[1]-fade[0]),0,1); fd=1-(t*t*(3-2*t)).astype(np.float32)
        def blur(m,inch):
            q=max(1,int(inch*s.p/6)); l=cv2.resize(m,(m.shape[1]//q,m.shape[0]//q),interpolation=cv2.INTER_AREA); l=cv2.GaussianBlur(l,(0,0),inch*s.p/q)
            return cv2.resize(l,(m.shape[1],m.shape[0]),interpolation=cv2.INTER_LINEAR)
        R=s.im[y0:y1,x0:x1]
        sh=blur(np.roll(a,round(.5*s.p),1),.75)*shadow*fd[:,None]; m=sh[sl][...,None]; R*=1-m; R+=rgb("#020A22")*m
        # grade: gentle contrast, cool light catching the outline
        g=f/255; g=np.clip(g*bright,0,1); g=g+(g-.5)*(0 if raw else .10)*(1-np.abs(2*g-1)); g=np.clip(g,0,1)
        # neutralise coloured studio light left in dark hair (top quarter only)
        lum=g.mean(2,keepdims=True); hz=np.clip(1-(np.arange(a.shape[0])-P)/(ch*.30),0,1)[:,None,None]; hz=np.minimum(hz*4,1); w=np.clip((.30-lum)/.18,0,1)*hz*(0 if raw else .75); g=g*(1-w)+lum*np.float32([1.06,.99,.95])*w
        e=np.clip(a-blur(a,.30),0,1)*2; e=(np.clip(e,0,1)*rim)[...,None]; L=rgb(glow)/255; g=1-(1-g)*(1-L*e*.55)
        m=(a*fd[:,None])[sl][...,None]; R*=1-m; R+=g[sl]*255*m; return s
    def floor(s,y0,y1,col,a=1):
        """Colour that rises from the base to seat the type."""
        A,B=round(y0*s.p),round(y1*s.p); t=np.linspace(0,1,B-A,dtype=np.float32); m=(a*t*t*(3-2*t))[:,None,None]
        s.im[A:B]=s.im[A:B]*(1-m)+rgb(col)*m; s.im[B:]=s.im[B:]*(1-a)+rgb(col)*a; return s
    def save(s,path):
        rng=np.random.default_rng(7); 
        for y in range(0,s.h,512): s.im[y:y+512]+=rng.normal(0,1.3,s.im[y:y+512].shape[:2]).astype(np.float32)[...,None]
        im=np.clip(s.im,0,255).astype(np.uint8); s.im=None
        from PIL import Image; Image.fromarray(im).save(path,quality=93,subsampling=0,dpi=(s.p,s.p)); return im
