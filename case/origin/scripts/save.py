import os,sys,json,hashlib
P='/home/claude/cad-cb29/project'; B=sys.argv[1]
h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
L=[f for f in sorted(os.listdir(P)) if not os.path.exists(f'{B}/{f}') or h(f'{P}/{f}')!=h(f'{B}/{f}')]
print(json.dumps([{"as":"project/"+f,"path":f"{P}/{f}"} for f in L])); print([f for f in os.listdir(B) if not os.path.exists(f'{P}/{f}')])
