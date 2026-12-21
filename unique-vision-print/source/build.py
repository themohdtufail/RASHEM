import os, json, subprocess, gen
os.makedirs("out/svg", exist_ok=True); os.makedirs("out/preview", exist_ok=True); os.makedirs("out/rgb", exist_ok=True); os.makedirs("out/print-cmyk", exist_ok=True)
jobs = []
for name, fn, W, H in gen.PIECES:
    open(f"out/svg/UV_{name}_v1.svg", "w").write(fn()); jobs.append([f"UV_{name}_v1", W, H])
json.dump(jobs, open("out/jobs.json", "w"))
