"""Short copper hair, hair by hair, with goggles pushed up on the head."""
import numpy as np, hair
from parts import *
from scipy.spatial import cKDTree
from mathutils.bvhtree import BVHTree
def hairline(H):
    c=H.c
    def line(V):
        D=V-c; az=np.arctan2(np.abs(D[:,0]),D[:,2]); el=np.arctan2(D[:,1],np.hypot(D[:,0],D[:,2])); low=np.interp(az,[0,.35,.75,1.05,1.35,1.55,1.8,2.2,3.15],[.62,.60,.42,.16,-.10,.10,.0,-.50,-.60]); return (el-low)*.11
    return line
def groom(B,J,strap=None,n_guides=1100,n=52000,steps=16,seed=2,wind=(.34,.05,-.16)):
    H=hair.Head(B,J); line=hairline(H); r=np.random.default_rng(seed); m=H.m; T=m.V[m.F]; area=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1); cen=T.mean(1); ok=(line(cen)>-.002)&(cen[:,1]>H.c[1]-.12); pr=np.where(ok,area,0); pr/=pr.sum(); N=m.normals()
    def roots(k):
        f=r.choice(len(pr),k,p=pr); u=r.random((k,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1); p=(T[f]*w[:,:,None]).sum(1); q=(N[m.F[f]]*w[:,:,None]).sum(1); return p,q/np.linalg.norm(q,axis=1,keepdims=True)
    bv=H.bv
    def near(P):
        o=np.zeros_like(P); q=np.zeros_like(P)
        for i,p in enumerate(P): h=bv.find_nearest(p.tolist()); o[i]=h[0]; q[i]=h[1]
        return o,q,((P-o)*q).sum(1)
    def run(P,Nn,layer,ph):
        D=P-H.c; D/=np.linalg.norm(D,axis=1,keepdims=True); part=.030; side=np.where(P[:,0]>part,1.,-1.); az=np.arctan2(np.abs(D[:,0]),D[:,2]); el=D[:,1]; front=np.clip(1.15-az,0,1)*np.clip((el-.15)/.4,0,1); nape=np.clip((-el+.05)/.45,0,1); back=np.clip((az-1.7)/.8,0,1)
        ln=.205+.070*front*(side<0)+.030*front*(side>0)-.045*back-.110*nape; ln*=(.70+.30*np.clip(line(P)/.016,0,1))*(.74+.40*r.random(len(P)))*(.86+.20*layer); ln=np.where((side>0)&(az>.7)&(az<1.6),ln*.90,ln)
        d=Nn*(.30+.45*front)[:,None]+np.stack([side*(.55+.35*front),-.05+.25*front,-.25-.35*back+.45*front],1)*.9; d/=np.linalg.norm(d,axis=1,keepdims=True); out=[P.copy()]; X=P.copy(); ds=(ln/(steps-1))[:,None]; w=np.array(wind)
        for i in range(1,steps):
            t=i/(steps-1); flow=np.stack([side*(1.08-1.45*t)*np.where(side<0,1.0,.56),-.24-1.55*t**.7-.45*nape,-.30*(1-front)*(1-t*.4)-.06+.24*front*(1-t)**1.5-.30*front*t],1)+w*(.20+.55*t)*np.clip(.35+layer*.9,0,1.2)[:,None]; flow/=np.linalg.norm(flow,axis=1,keepdims=True); d=d*.54+flow*.46; d/=np.linalg.norm(d,axis=1,keepdims=True); wob=np.cross(d,[0,1.,0]); wn=np.linalg.norm(wob,axis=1,keepdims=True); wob/=np.maximum(wn,1e-6); X=X+d*ds+wob*(np.cos(ph+t*7.5)*.0042*t)[:,None]+np.array([0,1,0])*(np.sin(ph*1.7+t*6.5)*.0014)[:,None]
            o,q,h=near(X); want=.0015+(.006+.022*layer*(1+.35*np.clip(el,0,1)))*np.sin(np.clip(t*1.7,0,1.57))*(1-.45*nape)*(1-.35*t)
            if strap is not None: dist=np.abs((X-strap[0])@strap[1]); want=want*(1-.80*np.exp(-(dist/.045)**2)*((X[:,2]>-.9)))
            low=h<want; X[low]+=q[low]*(want[low]-h[low])[:,None]; 
            if strap is not None: hi=(dist<.017)&(h>.0125); X[hi]-=q[hi]*(h[hi]-.0125)[:,None]
            out.append(X.copy())
        return np.stack(out,1),side
    gp,gn=roots(n_guides); G,gs=run(gp,gn,r.beta(1.2,1.6,n_guides),r.uniform(0,6.28,n_guides)); cp,cn=roots(n); cs=np.where(cp[:,0]>.030,1.,-1.); res=np.zeros((n,steps,3)); t=np.linspace(0,1,steps)
    for s in (1,-1):
        gi=np.nonzero(gs==s)[0]; ci=np.nonzero(cs==s)[0]; tr=cKDTree(gp[gi]); d,i=tr.query(cp[ci],k=3); w=1/(d+.0015)**2; w/=w.sum(1,keepdims=True); R=G[gi]-G[gi][:,:1]; mix_=(R[i]*w[:,:,None,None]).sum(1); own=R[i[:,0]]+(G[gi][i[:,0],0]-cp[ci])[:,None]*(t**1.3)[None,:,None]*.80; k=(.62*np.clip(t*1.4,0,1)**1.2)[None,:,None]; res[ci]=cp[ci][:,None]+mix_*(1-k)+own*k
    # Loose, natural hairs.
    amp=r.exponential(.0016,n)+.0006; a1,a2=r.uniform(0,6.28,(2,n)); fr=r.uniform(3,8,n); res+=np.stack([np.cos(a1[:,None]+fr[:,None]*t)*amp[:,None]*t,np.sin(a2[:,None]+fr[:,None]*t)*amp[:,None]*t*.7,np.sin(a1[:,None]*1.3+fr[:,None]*t)*amp[:,None]*t],2); cut_=np.clip(r.beta(2.6,1.2,n)*.70+.32,0,1); tt=t[None]*cut_[:,None]*(steps-1); j=np.minimum(tt.astype(int),steps-2); f=(tt-j)[...,None]; rr=np.arange(n)[:,None]; res=res[rr,j]*(1-f)+res[rr,j+1]*f
    for i in range(1,steps):
        X=res[:,i]; o,q,h=near(X); low=h<.0012; X[low]+=q[low]*(.0012-h[low])[:,None]
    return res,H
def goggles(H,off=.030):
    """Two round lenses on the front of the hair, and a strap around the head."""
    parts={}; C=[]; 
    for s in (1,-1):
        p,n=H.hit([s*.37,.70,.74]); n=n*.75+np.array([0,.42,.60])*.45+np.array([s*.10,0,0]); n/=np.linalg.norm(n); x=np.cross([0,1,0],n); x/=np.linalg.norm(x); ax=np.stack([x,np.cross(n,x),n],1); c=p+n*off; C.append((c,ax)); 
        def turn(prof,name,nseg=64,ov=1.14):
            a=np.linspace(0,2*np.pi,nseg,endpoint=False); R=np.array([[[q*np.cos(t)*ov,q*np.sin(t)*.94,z] for t in a] for q,z in prof]); m=grid(R,True); m.V=c+m.V@ax.T; return outward_closed(m)
        parts[f'pad{s}']=turn([(.030,-.012),(.0400,-.013),(.0440,-.004),(.0430,.006),(.0380,.008),(.030,.006)],'pad'); parts[f'rim{s}']=turn([(.0305,.006),(.0385,.0055),(.0410,.0085),(.0410,.0150),(.0385,.0185),(.0340,.0185),(.0325,.0160),(.0320,.010)],'rim'); parts[f'lens{s}']=turn([(.0328,.0135),(.024,.0165),(.012,.0185),(.0005,.0190)],'lens')
        for t in np.linspace(0,2*np.pi,8,endpoint=False)+.2: parts[f'screw{s}{t:.1f}']=dome(.0022,c+ax@np.array([np.cos(t)*.0395*1.14,np.sin(t)*.0395*.94,.0165]),ax,.6,'gold',n=10,k=4)
    (c1,a1),(c2,a2)=C; mid=(c1+c2)/2; up=mid[1]; L=np.linspace(0,1,9); br=np.array([c1+a1@np.array([-.036,0,.010]),mid+np.array([0,.006,.014]),c2+a2@np.array([.036,0,.010])]); q=np.array([br[0]*(1-t)**2+2*t*(1-t)*br[1]+t*t*br[2] for t in L]); parts['bridge']=tubeline(q,.0042,12,'gold')
    # The strap goes around the back of the head.
    bk=H.hit([0,.10,-1])[0]+np.array([0,0,-.0]); n=np.cross(c1-c2,bk-mid); n/=np.linalg.norm(n); n=n if n[1]>0 else -n; o=(mid+bk)/2; pts=H.m.V; c,r,D,(nn,u,v)=outline(pts,o,n,[0,0,1],.010,160,4); ang=np.arange(160)/160*2*np.pi; X=o+((c+D*(r+.0160)[:,None])[:,:1]*u+(c+D*(r+.0160)[:,None])[:,1:]*v); keep=[i for i in range(160) if .74<ang[i]<2*np.pi-.74]; X=X[keep]; 
    for k,(c0,ax0) in enumerate(C):
        e=c0+ax0@np.array([(.047 if c0[0]>0 else -.047),0,-.002]); i=0 if np.linalg.norm(X[0]-e)<np.linalg.norm(X[-1]-e) else -1
        add=np.array([e*(1-t)+X[i]*t for t in np.linspace(0,1,5)[:-1]]); X=np.concatenate([add,X]) if i==0 else np.concatenate([X,add[::-1]])
    for _ in range(3): X[1:-1]=(X[:-2]+2*X[1:-1]+X[2:])/4
    out=X-o; out-=np.outer(out@n,n); out/=np.linalg.norm(out,axis=1,keepdims=True); prof=[(-.013,-.0018),(-.013,.0016),(-.010,.0024),(.010,.0024),(.013,.0016),(.013,-.0018)]; parts['gstrap']=outward_closed(grid(np.array([X+n*a+out*b for a,b in prof]+[X+n*prof[0][0]+out*prof[0][1]]),False)); g=parts['gstrap']; N=g.normals(); 
    return parts,(o,n)
if __name__=='__main__':
    import pilot, pilot_face as pf, studio as st, time
    from PIL import Image
    B,J,V=pilot.full_skin(pilot.S); H=hair.Head(B,J); g,strap=goggles(H); t=time.time(); R,H=groom(B,J,strap); print('hair',R.shape,round(time.time()-t))
    O='/home/claude/hero/out/'; ims=[]
    for k,(e,t) in enumerate((((.0,2.24,2.7),(0,2.20,0)),((1.55,2.26,2.1),(0,2.20,0)),((-2.5,2.3,.2),(0,2.20,0)))):
        st.reset((700,860),32); pf.build(pilot.S); st.strands('hair',R,.00042,st.hair_material(pf.SKIN['hair'],.24,.10),.2)
        for n,m in g.items(): st.add_mesh(n,m.V,m.F,st.material(n,(.80,.56,.28),.28,1) if n[:3] in('rim','bri','scr') else st.material(n,(.10,.30,.32),.06,.55,coat=1,coat_rough=.02) if n[:4]=='lens' else st.material(n,(.20,.10,.07),.5,bump=('noise',140,.25,.002)))
        pf.lights(); st.camera(e,t,135); st.shoot(O+f'ph{k}.png'); ims.append(Image.open(O+f'ph{k}.png').convert('RGB'))
    im=Image.new('RGB',(2100,860)); [im.paste(x,(i*700,0)) for i,x in enumerate(ims)]; im.save(O+'ph.png')
