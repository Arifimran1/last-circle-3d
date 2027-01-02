"""Building blocks for outfits: bands, belts, boots, panels, plates and small things. Every part knows its pattern coordinates ("p", in metres) and its material ("k")."""
import numpy as np, hashlib, os, pickle
from cloth import *
from scipy.spatial import ConvexHull
from mathutils.bvhtree import BVHTree
KINDS='skin eye lash hair beard shirt waistcoat trousers coat lapel cuff tail leather strap gold metal gamcha boot bootcuff sole cloth ivory teal collar panel sash glove leggings plate corset ribbon haircap beardcap'.split()
def kind(name):
    if name not in KINDS: KINDS.append(name)
    return KINDS.index(name)
def join(*ms):
    keys=set.intersection(*[set(m.a) for m in ms]); V=[];F=[];n=0;A={k:[] for k in keys}
    for m in ms: V.append(m.V); F.append(m.F+n); n+=len(m.V); [A[k].append(m.a[k]) for k in keys]
    return Mesh(np.concatenate(V),np.concatenate(F),**{k:np.concatenate(v) for k,v in A.items()})
def grid(P,closed=False,**a):
    """P: rows x columns x 3."""
    r,c=P.shape[:2]; idx=np.arange(r*c).reshape(r,c); F=[]
    cc=c if closed else c-1
    j=np.arange(cc); k=(j+1)%c
    for i in range(r-1):
        A,B,C,D=idx[i,j],idx[i,k],idx[i+1,k],idx[i+1,j]; F+= [np.stack([A,C,B],1),np.stack([A,D,C],1)]
    return Mesh(P.reshape(-1,3),np.concatenate(F),**{q:np.asarray(v,float).reshape(r*c,-1) for q,v in a.items()})
def flip(m): return Mesh(m.V,m.F[:,::-1],**m.a)
def outline(pts,o,n,u,slab,count=72,soft=3):
    """The outer line of points near a plane, as a closed ring around the middle."""
    n=np.asarray(n,float)/np.linalg.norm(n); u=np.asarray(u,float)-n*np.dot(u,n); u/=np.linalg.norm(u); v=np.cross(n,u); d=(pts-o)@n
    while (np.abs(d)<slab).sum()<6: slab*=1.5
    q=pts[np.abs(d)<slab]; X=np.stack([(q-o)@u,(q-o)@v],1); h=X[ConvexHull(X).vertices]; c=(h.min(0)+h.max(0))/2; ang=np.arange(count)/count*2*np.pi; D=np.stack([np.cos(ang),np.sin(ang)],1); r=np.zeros(count)
    for a,b in zip(h,np.roll(h,-1,0)):
        a=a-c;b=b-c;e=b-a; den=D[:,0]*e[1]-D[:,1]*e[0]
        with np.errstate(all='ignore'):
            t=(a[0]*e[1]-a[1]*e[0])/den; s=(a[0]*D[:,1]-a[1]*D[:,0])/den
        ok=(t>0)&(s>=-1e-6)&(s<=1+1e-6)&np.isfinite(t); r=np.where(ok,np.maximum(r,t),r)
    for _ in range(soft): r=(np.roll(r,1)+2*r+np.roll(r,-1))/4
    return c,r,D,(n,u,v)
def band(pts,o,n,u,wide,thick,rows=6,count=72,lift=.002,flare=0,kindname='leather',arc=None,slab=.014,soft=3,edge=.004):
    """A belt, cuff or collar around points. It has a rounded edge, and "flare" makes the top wider."""
    o=np.asarray(o,float); prof=[(-.5,-.3,0)]+[(-.5,.45,0),(-.5,1,edge)]+[(x,1.0,0) for x in np.linspace(-.5,.5,rows)[1:-1]]+[(.5,1,-edge),(.5,.45,0),(.5,-.3,0)]
    R=[];PP=[];peri=None; cache={}
    for a,t,e in prof:
        h=a*wide+e; key=round(a,3)
        if key not in cache: cache[key]=outline(pts,o+np.asarray(n)/np.linalg.norm(n)*a*wide,n,u,slab,count,soft)
        c,r,D,(nn,uu,vv)=cache[key]; rr=r+lift+t*thick+flare*(a+.5); X=c+D*rr[:,None]; R.append(o+nn*h+X[:,:1]*uu+X[:,1:]*vv)
        if peri is None: q=np.concatenate([X,X[:1]]); peri=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))])
        PP.append(np.stack([peri[:-1],np.full(count,h)],1))
    R=np.array(R); PP=np.array(PP)
    if arc is not None:
        ang=np.arange(count)/count*2*np.pi; a0,a1=arc; sel=[i for i in range(count) if (ang[i]-a0)%(2*np.pi)<=(a1-a0)]; sel.sort(key=lambda i:(ang[i]-a0)%(2*np.pi)); R=R[:,sel]; PP=PP[:,sel]; m=grid(R,False,p=PP)
    else:
        # The ring is closed twice, so the pattern has no jump.
        R=np.concatenate([R,R[:,:1]],1); last=PP[:,:1].copy(); last[:,:,0]=peri[-1]; PP=np.concatenate([PP,last],1); m=grid(R,False,p=PP)
    m.a['k']=np.full((len(m.V),1),kind(kindname)); return outward(m)
def outward(m):
    N=m.normals(); c=m.V.mean(0); return flip(m) if ((m.V-c)*N).sum()<0 else m
def box(size,at,axes=np.eye(3),round_=.25,kindname='leather',n=5):
    """A block with soft edges."""
    L=[];F=[];cnt=0; t=np.linspace(-1,1,n)
    for ax in range(3):
        for s in (-1,1):
            a,b=np.meshgrid(t,t,indexing='ij'); P=np.zeros((n,n,3)); P[...,ax]=s; P[...,(ax+1)%3]=a; P[...,(ax+2)%3]=b; idx=np.arange(n*n).reshape(n,n)+cnt; cnt+=n*n
            q=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1).reshape(-1,4); q=q if s>0 else q[:,::-1]; F+= [q[:,[0,1,2]],q[:,[0,2,3]]]; L.append(P.reshape(-1,3))
    P=np.concatenate(L); S=np.linalg.norm(P,axis=1,keepdims=True); I=np.clip(P,-(1-round_),1-round_); d=P-I; P2=I+d/np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9)*round_*(np.linalg.norm(d,axis=1,keepdims=True)>0)
    size=np.asarray(size)/2; V=P2*size; m=Mesh(np.asarray(at)+V@np.asarray(axes).T,np.concatenate(F),p=V[:,:2]); m.a['k']=np.full((len(V),1),kind(kindname)); return weld_keep(m)
def weld_keep(m): return weld(m,1e-6)
def ring_shape(R,r,at,axes,squash=(1,1),kindname='metal',n=28,k=8,square=False):
    a=np.linspace(0,2*np.pi,n,endpoint=False); b=np.linspace(0,2*np.pi,k,endpoint=False); C=np.stack([np.cos(a),np.sin(a)],1)
    if square: C=C/np.maximum(np.abs(C).max(1,keepdims=True)**.75,1e-9)
    P=np.array([[[(R+r*np.cos(q))*c[0]*squash[0],(R+r*np.cos(q))*c[1]*squash[1],r*np.sin(q)] for q in b] for c in C]); P=np.concatenate([P,P[:1]],0); m=grid(P,True); m=weld(m,1e-6); m.V=np.asarray(at)+m.V@np.asarray(axes).T; m.a['p']=m.V[:,:2].copy(); m.a['k']=np.full((len(m.V),1),kind(kindname)); return outward_closed(m)
def outward_closed(m):
    vol=np.einsum('ij,ij->i',m.V[m.F[:,0]]-m.V.mean(0),np.cross(m.V[m.F[:,1]]-m.V.mean(0),m.V[m.F[:,2]]-m.V.mean(0))).sum(); return flip(m) if vol<0 else m
def dome(r,at,axes,high=.5,kindname='gold',n=12,k=4):
    b=np.linspace(0,np.pi/2,k+1); a=np.linspace(0,2*np.pi,n,endpoint=False); P=np.array([[[r*np.sin(x)*np.cos(y),r*np.sin(x)*np.sin(y),r*high*np.cos(x)] for y in a] for x in b]); m=weld(grid(P,True),1e-7); m.V=np.asarray(at)+m.V@np.asarray(axes).T; N=m.normals(); m=m if (N@np.asarray(axes)[:,2]).mean()>0 else flip(m); m.a['p']=m.V[:,:2].copy(); m.a['k']=np.full((len(m.V),1),kind(kindname)); return m
def on_surface(m,point,away):
    """Where a line from a point hits a part, and the axes there (x to the side, y up, z out)."""
    bv=BVHTree.FromPolygons(m.V.tolist(),m.F.tolist()); away=np.asarray(away,float)/np.linalg.norm(away); h=bv.ray_cast((np.asarray(point)+away*2).tolist(),(-away).tolist()); at=np.array(h[0]); z=np.array(h[1]); z=z if z@away>0 else -z
    f=m.F[h[2]]; x=np.cross([0,1,0],z); x/=np.linalg.norm(x); return at,np.stack([x,np.cross(z,x),z],1)
def tubeline(P,r,k=10,kindname='cloth',flat=1.0,up=(0,1,0),fold=None):
    """A tube along a line. r can change along the way."""
    P=np.asarray(P,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); r=np.broadcast_to(r,len(P)); a=np.linspace(0,2*np.pi,k,endpoint=False); rows=[]; L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); pp=[]
    n=np.cross(T[0],up); n/=np.linalg.norm(n)
    for i in range(len(P)):
        n=n-T[i]*(n@T[i]); n/=np.linalg.norm(n); b=np.cross(T[i],n); rr=r[i]*(1 if fold is None else fold(L[i],a)); rows.append(P[i]+(np.cos(a)*rr)[:,None]*n*flat+(np.sin(a)*rr)[:,None]*b); pp.append(np.stack([np.full(k,L[i]),a*r[i]],1))
    m=grid(np.array(rows),True,p=np.array(pp)); m.a['k']=np.full((len(m.V),1),kind(kindname)); return outward_closed(m)
# ---- Boots, from rounded volumes ----
def smin(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k/4
def boot(B,J,x,top,cell=.0065,fat=.016,foot_wide=1.0,cuff=0,heel=.035,kindname='boot',length=1.0,pointed=.0):
    from skimage.measure import marching_cubes
    H=np.array([x*.118,1.2,0]); d=np.array([x*np.sin(body.LEG_SPREAD),-np.cos(body.LEG_SPREAD),0]); s=np.array([np.cos(body.LEG_SPREAD),x*np.sin(body.LEG_SPREAD),0]); A=H+d*1.1; yaw=x*.1; fw=np.array([np.sin(yaw),0,np.cos(yaw)]); sd=np.array([np.cos(yaw),0,-np.sin(yaw)])
    own=divide(Mesh(B.V,B.F),2).V; own=own[(own[:,0]*x>0)&(own[:,1]<.75)]; t=(own-H)@d; ts=np.arange(.56,1.05,.02); C=[]
    for q in ts:
        k=own[np.abs(t-q)<.02]; k=k[((k-A)@fw<.1)|(q<1.0)]; a=(k-H)@s; z=k[:,2]; C.append([(a.min()+a.max())/2,(z.min()+z.max())/2,(a.max()-a.min())/2+fat,(z.max()-z.min())/2+fat])
    C=np.array(C); C[ts>.99]=C[np.argmin(np.abs(ts-.98))]
    for _ in range(3): C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
    lo=np.array([A[0]-.16,-.004,-.16]); hi=np.array([A[0]+.16+(.05 if x>0 else .05),1.2-top*np.cos(.13)+.02,.36]); lo[0]-=.05; hi[0]+=.0
    n=np.ceil((hi-lo)/cell).astype(int); g=[lo[i]+np.arange(n[i])*cell for i in range(3)]; X,Y,Z=np.meshgrid(*g,indexing='ij'); P=np.stack([X,Y,Z],-1)
    T=(P-H)@d; S_=(P-H)@s; c=[np.interp(T,ts,C[:,i]) for i in range(4)]
    wide=1+ (cuff*np.clip((top+.11-T)/.11,0,1) if cuff else 0)
    shaft=(np.sqrt(((S_-c[0])/(c[2]*wide))**2+((Z-c[1])/(c[3]*wide))**2)-1)*np.minimum(c[2],c[3]); shaft=np.maximum(shaft,top-T); shaft=np.maximum(shaft,T-1.13)
    # The foot: how wide and high it is from the heel (0) to the toes (1).
    L=(.345)*length; f=((P-A)@fw+.082)/L; q=(P-A)@sd; prof=np.array([[0,.030,.10],[.08,.046,.125],[.2,.052,.15],[.34,.050,.145],[.5,.054,.112],[.65,.062,.088],[.78,.062,.074],[.9,.050,.062],[1.0,.026,.046]]); prof[:,1]*=foot_wide; prof[-2,1]*=1-pointed*.5; prof[-1,1]*=1-pointed
    w=np.interp(f,prof[:,0],prof[:,1]); h=np.interp(f,prof[:,0],prof[:,2]); mid=np.interp(f,[0,.3,.7,1],[0,.0,.006*x*-1,.012*x*-1]); base=np.interp(f,[0,.25,.45,1],[heel,heel,.02,.02])
    yy=(Y-base)/np.maximum(h-base,.01); foot=(np.maximum(0,np.abs((q-mid)/w))**2.3+np.maximum(0,np.abs(np.clip(yy,0,None)))**2.0)**(1/2.1)-1; foot=foot*np.minimum(w,h-base)*.8; foot=np.maximum(foot,base-Y); foot=np.maximum(foot,-f*L); foot=np.maximum(foot,(f-1)*L)
    r=smin(shaft,foot,.05)
    V,F,_,_=marching_cubes(r,0); V=lo+V*cell; m=Mesh(V,F); m=weld(m,1e-4); m=outward_closed(m); m=m.smooth(6,.5)
    # Open at the top.
    T=(m.V-H)@d; m=cut(m,T-top-.006); ank=np.clip(((m.V-H)@d-.95)/.2,0,1)
    u=np.arctan2(m.V[:,2]-np.interp((m.V-H)@d,ts,C[:,1]),(m.V-H)@s); m.a['p']=np.stack([u*.08,(m.V-H)@d],1); m.a['k']=np.full((len(m.V),1),kind(kindname))
    # The sole is a flat block with its own edge, and the heel stands under the back.
    parts=[m]
    def sole(f0,f1,y0,y1,out,name):
        ff=np.linspace(0,1,26); f=f0+(f1-f0)*ff; ww=np.interp(f,prof[:,0],prof[:,1])+out; mm=np.interp(f,[0,.3,.7,1],[0,0,-.006*x,-.012*x]); end0=.02; right=[];left=[]
        for fi,wi,mi in zip(f,ww,mm): right.append([fi*L-.082,mi+wi]); left.append([fi*L-.082,mi-wi])
        loop=np.array(right+[[f1*L-.082+out*.8,mm[-1]+ww[-1]*.5],[f1*L-.082+out*.8,mm[-1]-ww[-1]*.5]]+left[::-1]+([[f0*L-.082-out*.8,-ww[0]*.5],[f0*L-.082-out*.8,ww[0]*.5]] if f0<.02 else [])); c=loop.mean(0)
        rows=[]; 
        for y,k in ((y1,.0),(y1,.96),(y1-.003,1.0),(y0+.004,1.0),(y0,.97),(y0,.0)): rows.append([A*[1,0,1]+fw*(c[0]+(p[0]-c[0])*k)+sd*(c[1]+(p[1]-c[1])*k)+np.array([0,y,0]) for p in loop])
        g=grid(np.array(rows),True); g=outward_closed(g); g.a['p']=g.V[:,[0,2]].copy(); g.a['k']=np.full((len(g.V),1),kind(name)); return g
    parts.append(sole(.30,1.0,0,.024,.006,'sole')); parts.append(sole(0,.33,heel-.012,heel+.004,.006,'sole')); parts.append(sole(0,.27,0,heel-.008,.002,'sole'))
    r=join(*parts); return r,(H,d,s)
# ---- Cloth that hangs: coat tails, skirts, sashes ----
def panel(ring,a0,a1,y1,cols,rows,flare,ripple=.012,waves=9,y_end=None,kindname='cloth',lean=0):
    """ring(angle) gives the top line. 0 is the front, and a quarter turn is the left side of the body."""
    ang=np.linspace(a0,a1,cols); top=np.array([ring(a) for a in ang]); c=np.array([0,0,top[:,2].mean()*0]); R=[];PP=[]; s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(top,axis=0),axis=1))])
    for i in range(rows):
        t=i/(rows-1); end=y1 if y_end is None else y1+(np.array([y_end(a) for a in ang])-y1); y=top[:,1]+(end-top[:,1])*t; out=np.stack([np.sin(ang),0*ang,np.cos(ang)],1); k=flare*t+ripple*np.sin(ang*waves+1.3)*t; P=top+out*k[:,None]; P[:,1]=y; R.append(P); PP.append(np.stack([s*(1+flare*t*2)-s[-1]*(1+flare*t*2)/2,top[:,1]-y],1))
    m=grid(np.array(R),False,p=np.array(PP),t=np.repeat(np.linspace(0,1,rows),cols)[:,None],ang=np.tile(ang,rows)[:,None]); m.a['k']=np.full((len(m.V),1),kind(kindname)); return outward_xz(m)
def outward_xz(m):
    N=m.normals(); return flip(m) if (N*(m.V*[1,0,1])).sum()<0 else m
def thicken(m,d=.004):
    """Gives cloth an inner side, so it can be seen from both sides."""
    n=len(m.V); N=m.normals(); E=np.concatenate([m.F[:,[0,1]],m.F[:,[1,2]],m.F[:,[2,0]]]); S=np.sort(E,1); U,inv,c=np.unique(S,axis=0,return_inverse=True,return_counts=True); b=E[c[inv.ravel()]==1]
    F=np.concatenate([m.F,m.F[:,::-1]+n,np.stack([b[:,1],b[:,0],b[:,0]+n],1),np.stack([b[:,1],b[:,0]+n,b[:,1]+n],1)]); return Mesh(np.concatenate([m.V,m.V-N*d]),F,**{k:np.concatenate([v,v]) for k,v in m.a.items()},inner=np.repeat([0.,1.],n)[:,None])
# ---- Bones ----
def bind(m,B,only=None):
    """Takes the weights of the nearest spot on the body."""
    F=B.F
    if only is not None: F=F[(B.a['w'][F][:,:,only].sum(2)>.5).all(1)]
    bv=BVHTree.FromPolygons(B.V.tolist(),F.tolist()); W=np.zeros((len(m.V),B.a['w'].shape[1]))
    for i,p in enumerate(m.V):
        q,n,f,d=bv.find_nearest(p.tolist()); t=F[f]; a,b,c=B.V[t]; T=np.stack([b-a,c-a],1); uv=np.linalg.lstsq(T,np.array(q)-a,rcond=None)[0]; u=np.clip(np.array([1-uv.sum(),uv[0],uv[1]]),0,1); W[i]=(u/u.sum())@B.a['w'][t]
    m.a['w']=W; return m
def rigid(m,B,at=None):
    c=np.asarray(m.V.mean(0) if at is None else at); d=np.linalg.norm(B.V-c,axis=1); k=np.argsort(d)[:12]; m.a['w']=np.repeat(B.a['w'][k].mean(0)[None],len(m.V),0); return m
def cached(name,key,make):
    os.makedirs('cache',exist_ok=True); h=hashlib.md5(pickle.dumps(key)).hexdigest()[:12]; f=f'cache/{name}_{h}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    r=make(); pickle.dump(r,open(f,'wb')); print('made',name); return r

def facing(solid,left,right,ys,cols,away=(0,0,1),lift=.006,thick=.01,kindname='lapel',raised=.0,rounds=3,curl=.006):
    """A clean strip of cloth that lies on other parts: from left(y) to right(y), seen from the front."""
    bv=BVHTree.FromPolygons(solid.V.tolist(),solid.F.tolist()); u=np.linspace(0,1,cols); P=np.zeros((len(ys),cols,3)); pp=np.zeros((len(ys),cols,2)); e=np.zeros((len(ys),cols,1)); d=np.asarray(away,float); d/=np.linalg.norm(d)
    for i,y in enumerate(ys):
        for j,t in enumerate(u):
            x=left(y)+(right(y)-left(y))*t; h=bv.ray_cast((np.array([x,y,0])+d*1.5).tolist(),(-d).tolist()); P[i,j]=[x,y,h[0][2] if h[0] is not None else np.nan]; pp[i,j]=[x,y]; w=abs(right(y)-left(y)); e[i,j]=min((1-t)*w,(y-ys[0]) if ys[0]<ys[-1] else 9,abs(ys[-1]-y)+.02)
    Z=P[...,2]; 
    for i in range(len(ys)):
        ok=np.isfinite(Z[i]); Z[i]=np.interp(u,u[ok],Z[i][ok]) if ok.any() else Z[i-1]
    for _ in range(rounds):
        Q=np.pad(Z,1,mode='edge'); M=(Q[:-2,1:-1]+Q[2:,1:-1]+Q[1:-1,:-2]+Q[1:-1,2:])/4; Z[:]=np.maximum(Z-.004,(Z+M)/2)
    Z+=lift+thick+raised*u[None]+curl*np.sin(u*np.pi)[None]
    m=grid(P,False,p=pp,edge=e); m=m if m.normals()[:,2].mean()>0 else flip(m); m.a['k']=np.full((len(m.V),1),kind(kindname)); return thicken(m,thick)
