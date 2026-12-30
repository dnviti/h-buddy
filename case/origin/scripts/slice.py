import subprocess,glob,os,sys,re
from concurrent.futures import ThreadPoolExecutor
D=sys.argv[1] if len(sys.argv)>1 else '/home/claude/h2/final/stl/'
SOLIDS=('bottom','ring','chamber','duct','base','test'); SUP=('duct','chamber_front')
def f(p):
    n=os.path.basename(p)[:-4]; g=f'/tmp/g_{n}.gcode'
    a=['prusa-slicer','--export-gcode','--layer-height','0.2','--first-layer-height','0.2','--nozzle-diameter','0.4','--filament-type','PETG','--filament-density','1.27','--perimeters','4','--top-solid-layers','5','--bottom-solid-layers','5','--bed-shape','0x0,256x0,256x256,0x256','--center','128,128','--perimeter-generator','arachne','--output',g]
    a+=['--fill-density','100%','--fill-pattern','rectilinear'] if n.startswith(SOLIDS) else ['--fill-density','20%']
    if n.startswith(SUP): a+=['--support-material','--support-material-buildplate-only','--support-material-threshold','40']
    if n.startswith(('dome','cap')): a+=['--brim-width','4']
    r=subprocess.run(a+[p],capture_output=True,text=True); o=r.stdout+r.stderr
    w=sorted({l.strip() for l in o.split('\n') if re.search(r'collaps|loose|long bridg|low bed|floating|stability|error|thin|unsupp|empty',l,re.I) and 'Detected' not in l})
    t=open(g).read() if os.path.exists(g) else ''; q=lambda s:(re.search(s,t) or [0,'?'])[1]
    return f"{n} | {q(r'estimated printing time .normal mode. = (.*)')} | {q(r'filament used .g. = (.*)')} g | {'; '.join(w) or 'no warning'}"
with ThreadPoolExecutor(3) as x:
    for l in x.map(f,sorted(glob.glob(D+'*.stl'))): print(l,flush=True)
