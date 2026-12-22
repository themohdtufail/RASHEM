import sys,os,time,numpy as np,cv2,onnxruntime as ort
o=ort.SessionOptions();o.enable_cpu_mem_arena=False;o.enable_mem_pattern=False;o.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
s=ort.InferenceSession('models/'+sys.argv[1],o,providers=['CPUExecutionProvider']);inp=s.get_inputs()[0].name
B='birefnet' in sys.argv[1]
def infer(b):
    x=cv2.resize(b[:,:,::-1],(1024,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    x=(x-[.485,.456,.406])/[.229,.224,.225] if B else x-.5
    r=s.run(None,{inp:x.astype(np.float32).transpose(2,0,1)[None]}); y=r[-1 if B else 0][0,0]
    if B: y=1/(1+np.exp(-y))
    return (y-y.min())/(y.max()-y.min())
for f in sys.argv[2:]:
    t=time.time();i=os.path.basename(f)[:-4];b=cv2.imread(f);H,W=b.shape[:2]
    a=infer(b);ys,xs=np.where(a>.4);p=.04
    x0,x1=int(max(0,xs.min()/1024-p)*W),int(min(1,xs.max()/1024+p)*W);y0,y1=int(max(0,ys.min()/1024-p)*H),int(min(1,ys.max()/1024+p)*H)
    np.savez(f'mask/{i}.npz',a=infer(b[y0:y1,x0:x1]).astype(np.float32),box=[x0,x1,y0,y1]);print(i,x1-x0,y1-y0,round(time.time()-t),flush=True)
