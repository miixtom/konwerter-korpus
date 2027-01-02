"""Ile dzieł trzeba do próby rozstrzygającej i którą zasadę przyjąć (propozycja w HIPOTEZA-ENG.md): moc_rozstrz.py. Losuje dzieła z wyników „dobor” (Jcz wobec obecnego), a błędy przelicza na zadany prawdziwy stosunek."""
import collections, os, re
import numpy as np
D=collections.defaultdict(dict)
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../dane/czyste/ocena/dobor_J_dok.tsv"),encoding="utf-8"):
    if l.startswith("DOK\t"):
        _,m,g,i,ln,ld,lg,lm,lb,b=l.rstrip("\n").split("\t"); D[m,g][i]=(int(lb),int(lg)+int(lm),float(b))
G=["stare ang.","stare pol.","wsp. ang. BN","wsp. ang. spoza BN"]; rng=np.random.default_rng(399); A={}
for g in G:
    w=collections.defaultdict(lambda:np.zeros(6))
    for i,o in D["obecny",g].items():
        a,b=D["Jca",g][i],D["Jcz",g][i]; w[re.sub(r"p\d+$","",i)]+=[o[0],b[0],o[1],b[1],b[2]-o[2],1]
    A[g]=np.array(list(w.values()))
def proba(N,r,rw,B=3000):
    R={}
    for g,n in zip(G,N):
        a=A[g].copy(); s=a.sum(0); a[:,1]*=r*s[0]/s[1]; a[:,3]*=rw*s[2]/s[3]; a[:,4]+= -a[:,4].sum()/s[5]*a[:,5]   # wyrazy: prawdziwa roznica 0
        X=a[rng.integers(0,len(a),(B,n))]; S=X.sum(1); o=[]
        for p,q in ((1,0),(3,2),(4,5)):
            v=S[:,p]/np.maximum(1,S[:,q]); e=X[:,:,p]-v[:,None]*X[:,:,q]; o.append((v,np.sqrt((e**2).sum(1))/np.maximum(1,S[:,q])))
        R[g]=o
    gr=lambda g,k:R[g][k][0]+1.645*R[g][k][1]
    codex=np.all([(gr(g,0)<=1.05)&(gr(g,1)<=1.05)&(R[g][2][0]-1.645*R[g][2][1]>=-.30) for g in G],0)
    sr=lambda k:(np.mean([R[g][k][0] for g in G],0),np.sqrt(np.sum([R[g][k][1]**2 for g in G],0))/4)
    a,b,c=sr(0),sr(1),sr(2); lacz=(a[0]+1.645*a[1]<=1.05)&(b[0]+1.645*b[1]<=1.05)&(c[0]-1.645*c[1]>=-.30)
    lacz1=(a[0]+1.645*a[1]<=1.05)&(c[0]-1.645*c[1]>=-.30)
    straz=np.all([(R[g][0][0]-1.645*R[g][0][1]<=1.05)&(R[g][1][0]-1.645*R[g][1][1]<=1.05)&(R[g][2][0]+1.645*R[g][2][1]>=-.30) for g in G],0)
    pkt=np.all([R[g][0][0]<=1.10 for g in G],0)
    return [x.mean()*100 for x in (codex,lacz&straz,lacz1&straz,lacz1&straz&pkt)],a[1].mean(),b[1].mean()
print("N | prawdziwy stosunek bledy/zgub | Codex na grupe | laczna obie miary+straznik | laczna bledy+straznik | + punkt<=1.10")
for N in ((44,44,22,56),(200,100,50,100),(250,150,60,100)):
    for r,rw in ((.90,.90),(.95,.95),(1,1),(1.05,1.05),(1.10,1.10)):
        p,s,t=proba(N,r,rw); print(N,f"{r:.2f}/{rw:.2f}"," ".join(f"{x:4.0f}%" for x in p),f"  sd {s:.3f} {t:.3f}")
