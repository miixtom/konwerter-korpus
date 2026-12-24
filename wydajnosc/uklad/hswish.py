# hs.py WE WY TRYB — aktywacja h-swish rozpisana na Add/Clip/Mul/Div → jeden węzeł (te same wagi)
import onnx,sys,numpy as np
from onnx import helper as H, numpy_helper as N
m=onnx.load(sys.argv[1]); g=m.graph; C={n.output[0]:N.to_array(n.attribute[0].t) for n in g.node if n.op_type=='Constant'}; C.update({i.name:N.to_array(i) for i in g.initializer})
P={o:n for n in g.node for o in n.output}; U={}
for n in g.node:
    for i in n.input: U.setdefault(i,[]).append(n)
sc=lambda x:float(C[x].reshape(-1)[0]) if x in C and C[x].size==1 else None
rm=set(); new={}; ile=0
for d in g.node:
    if d.op_type!='Div' or sc(d.input[1])!=6.0: continue
    mu=P.get(d.input[0]); 
    if mu is None or mu.op_type!='Mul': continue
    for a,b in ((0,1),(1,0)):
        cl=P.get(mu.input[b])
        if cl is not None and cl.op_type=='Clip' and sc(cl.input[1])==0 and sc(cl.input[2])==6: 
            ad=P[cl.input[0]]
            if ad.op_type=='Add' and ad.input[0]==mu.input[a] and sc(ad.input[1])==3 and all(len(U[z.output[0]])==1 for z in (ad,cl,mu)):
                x=mu.input[a]; ile+=1
                if sys.argv[3]=='hs': nn=[H.make_node('HardSwish',[x],[d.output[0]],name=f'hswish_{ile}')]
                else: nn=[H.make_node('HardSigmoid',[x],[f'hsig_{ile}'],alpha=1/6,beta=.5),H.make_node('Mul',[x,f'hsig_{ile}'],[d.output[0]])]
                new[id(d)]=nn; rm|={id(ad),id(cl),id(mu),id(d)}; break
out=[]
for n in g.node:
    if id(n) in new: out+=new[id(n)]
    elif id(n) not in rm: out.append(n)
used={i for n in out for i in n.input}|{o.name for o in g.output}; out=[n for n in out if n.op_type!='Constant' or n.output[0] in used]
del g.node[:]; g.node.extend(out)
if sys.argv[3]=='hs': m.opset_import[0].version=14
onnx.checker.check_model(m); onnx.save(m,sys.argv[2]); print('zamienione',ile,'węzłów',len(out))
