# Linear render -> straight-alpha 8-bit PNG used by scene.py
import sys, OpenEXR
import cv2,numpy as np
for n in sys.argv[1:]:
    ch=OpenEXR.File(f"r3d/{n}.exr").channels(); e=(ch["RGBA"].pixels if "RGBA" in ch else np.dstack([ch[c].pixels for c in "RGBA"])).astype(np.float32)[...,[2,1,0,3]]; a=np.clip(e[...,3:4],0,1); x=np.maximum(e[...,:3],0)/np.maximum(a,1e-4)*1.0
    x=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1); y=np.where(x<=.0031308,12.92*x,1.055*np.power(np.maximum(x,1e-6),1/2.4)-.055)
    ys,xs=np.where(a[...,0]>.02); s=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1]
    cv2.imwrite(f"cut/{n}.png",(np.dstack([y,a])*255+.5).astype(np.uint8)[s])
