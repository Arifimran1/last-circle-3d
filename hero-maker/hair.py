"""Hair: a cap of combed strands that follows the head, and many thin cards on top of it."""
import numpy as np, body
from parts import *
from mathutils.bvhtree import BVHTree
class Head:
    def __init__(s,B,J):
        k=(B.V[:,1]>J['head'][1]-.14)&(np.abs(B.V[:,0])<.16); s.m=B.keep(k[B.F].all(1)); s.m=divide(s.m,1).smooth(1,.3); s.bv=BVHTree.FromPolygons(s.m.V.tolist(),s.m.F.tolist()); up=s.m.V[s.m.V[:,1]>J['head'][1]+.02]; s.c=np.array([0,J['head'][1]+.075,(up[:,2].min()+up[:,2].max())/2-.012]); s.top=s.m.V[:,1].max()
        s.eye=B.V[0]*0; s.J=J
    def hit(s,d):
        d=np.asarray(d,float); d/=np.linalg.norm(d); h=s.bv.ray_cast((s.c+d*.5).tolist(),(-d).tolist()); return np.array(h[0]),np.array(h[1])
    def near(s,p): h=s.bv.find_nearest(np.asarray(p).tolist()); n=np.array(h[1]); return np.array(h[0]),n,(np.asarray(p)-np.array(h[0]))@n
def card(path,width,normal_from,u0,uw,cols=3,curve=.25,shade=0.,taper=(.55,1.0,.25)):
    P=np.asarray(path,float); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=P-normal_from if np.ndim(normal_from)==1 else np.asarray(normal_from); N=N-T*(N*T).sum(1,keepdims=True); N/=np.linalg.norm(N,axis=1,keepdims=True); X=np.cross(T,N); t=np.linspace(0,1,n); w=width*np.interp(t,[0,.35,1],taper); u=np.linspace(-1,1,cols); G=P[:,None]+X[:,None]*(u[None,:,None]*w[:,None,None]/2)-N[:,None]*((u**2)[None,:,None]*w[:,None,None]*curve)
    uv=np.stack([np.broadcast_to(u0+uw*(u+1)/2,(n,cols)),np.broadcast_to(t[:,None],(n,cols))],2); m=grid(G,False,p=uv,t=np.full((n,cols,1),shade),hn=np.repeat(N[:,None],cols,1)); m=m if (m.normals()*np.repeat(N,cols,0)).sum()>0 else flip(m); return m
def grow(H,root,d,length,steps,flow,lift,stiff=.5,gravity=0.,keep=.004,wobble=0,seed=0):
    p=np.asarray(root,float).copy(); d=np.asarray(d,float)/np.linalg.norm(d); out=[p.copy()]; r=np.random.default_rng(seed); ph=r.uniform(0,6.28)
    for i in range(steps-1):
        t=(i+1)/(steps-1); q,n,h=H.near(p); f=np.asarray(flow(p,t),float); f=f/np.linalg.norm(f); d=d*stiff+f*(1-stiff)+np.array([0,-gravity*t,0]); want=lift(t); d=d/np.linalg.norm(d); p=p+d*length/(steps-1); q,n,h=H.near(p); low=keep+want
        if h<low: p=p+n*(low-h)
        if wobble: p=p+np.cross(n,d)*np.sin(t*7+ph)*wobble
        out.append(p.copy())
    return np.array(out)
def trim(q,J):
    """Keeps hair off the nose and the eyes."""
    e=J['eye_l'][0]; bad=np.nonzero((np.abs(q[:,0])<.060)&(q[:,1]<e[1]+.020))[0]
    if not len(bad) or bad[0]<3: return q if not len(bad) else q[:4]
    k=bad[0]; t=np.linspace(0,k-.5,len(q)); i=np.minimum(t.astype(int),len(q)-2); f=(t-i)[:,None]; return q[i]*(1-f)+q[i+1]*f
def finish(cards,kindname):
    for c in cards: c.a.setdefault('chain',np.zeros((len(c.V),1)))
    m=join(*cards); m.a['k']=np.full((len(m.V),1),kind(kindname)); return m
def cap(H,inside,lift,pole,kindname='haircap'):
    """The combed layer on the head. "pole" is where the strands run to."""
    m=H.m; f=soften(m,inside(m.V),3); c=cut(m,f+.016); g=inside(c.V); c=c.smooth(10); up=np.array([H.near(p)[1] for p in c.V]); c.V=np.array([p+n*max(0,.0015-h) for p,(q,n,h) in zip(c.V,[H.near(p) for p in c.V])]); c.V=c.V+c.normals()*(np.clip(g/.04,0,1)*lift+.0012)[:,None]; c.a['edge']=g[:,None]
    a=pole-H.c; a/=np.linalg.norm(a); x=np.cross([0,0,1.],a) if abs(a[2])<.9 else np.cross([0,1.,0],a); x/=np.linalg.norm(x); y=np.cross(a,x); D=c.V-H.c; D/=np.linalg.norm(D,axis=1,keepdims=True); c.a['p']=np.stack([np.arctan2(D@y,D@x)*.11,np.arccos(np.clip(D@a,-1,1))*.12],1); c.a['dir']=D; c.a['k']=np.full((len(c.V),1),kind(kindname)); return c
def woman(B,J):
    H=Head(B,J); r=np.random.default_rng(4); c=H.c; out={}
    # Hairline, seen from the middle of the head.
    def line(V):
        D=V-c; az=np.arctan2(np.abs(D[:,0]),D[:,2]); el=np.arctan2(D[:,1],np.hypot(D[:,0],D[:,2])); low=np.interp(az,[0,.35,.75,1.05,1.35,1.55,1.8,2.2,3.15],[.60,.58,.40,.14,-.12,.10,.0,-.52,-.62]); return (el-low)*.11
    tie=H.hit([0,.62,-.80])[0]+np.array([0,.018,-.018]); out['haircap']=cap(H,line,.013,tie)
    cards=[]
    # Combed strands over the cap, for volume.
    for i in range(46):
        az=r.uniform(-np.pi,np.pi); 
        for el in (r.uniform(-.5,1.1),):
            d=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]); p,n=H.hit(d)
            if line(p[None])[0]<.012: p,n=H.hit([d[0],abs(d[1])+.55,d[2]])
            if line(p[None])[0]<.008: continue
            v=tie-p; L=np.linalg.norm(v)*1.12
            if L<.05: continue
            q=grow(H,p+n*.008,v,L,7,lambda a,t:tie-a+np.array([0,1e-4,0]),lambda t:.014+.010*np.sin(t*np.pi),.35); q[-1]=tie; cards.append(card(q,r.uniform(.035,.055),c,r.uniform(0,.72),.25,3,.18,r.uniform(-.25,.1),(.7,1,.45)))
    # The ponytail.
    for i in range(40):
        a=r.uniform(0,6.28); ring=.018*np.sqrt(r.uniform(.1,1)); o=np.array([np.cos(a)*ring,np.sin(a)*ring*.8,0]); ln=r.uniform(.40,.56); sp=r.uniform(.5,1.1); t=np.linspace(0,1,11); core=np.stack([.0*t,.030*np.sin(t*np.pi*.8)-.02*t-ln*np.maximum(0,t-.12)**1.35*1.05,-.10*np.sin(np.minimum(1,t*1.5)*np.pi/2)-.02*t+.035*np.sin(t*5.5)*t],1); sp_=(.35+1.9*np.sin(np.pi*np.clip(t*.9+.08,0,1))**.8*(1-.55*t))[:,None]; q=tie+core+np.array([np.cos(a),0,np.sin(a)*.8])*(ring*1.5*sp*sp_)+np.array([0,np.sin(a)*ring,0])*(1-t)[:,None]
        q+=np.stack([np.sin(t*6+a*3)*.006*t,0*t,np.cos(t*5+a*2)*.006*t],1); mid=tie+core; N=(q-mid)+np.array([np.cos(a),0,np.sin(a)])*.004; cards.append(card(q,r.uniform(.045,.07),N,r.uniform(0,.70),.28,3,.2,r.uniform(-.3,.15)*(1)+(ring/.018-.8)*.25,(.55,1,.35))); cards[-1].a['chain']=cards[-1].a['p'][:,1:2]+.001
    # The fringe: swept to the left from a parting above the right eye.
    for i in range(20):
        k=i/19; az=-.42+k*.86; p,n=H.hit([np.sin(az),.72+.06*np.cos(k*7),np.cos(az)]); side=1 if k>.16 else -1; ln=(.15+.09*k) if side>0 else .14; 
        flow=lambda a,t,s=side,k=k: np.array([s*(1.15-1.55*t),-.45-1.6*t,.05-.60*t])
        q=grow(H,p+n*.006,n*.45+np.array([side*.8,.30,.1]),ln,9,flow,lambda t:.011*np.sin(min(1,t*1.3)*np.pi*.8)+.010,.40,gravity=.35,keep=.007,wobble=.0012,seed=i); q=trim(q,J); cards.append(card(q,r.uniform(.026,.038),c,r.uniform(0,.75),.20,3,.05,r.uniform(-.1,.2),(.8,1,.15)))
    # Two long locks beside the face.
    for s in (1,-1):
        for j in range(5):
            p,n=H.hit([s*(.80+.03*j),.50-.06*j,.60-.05*j]); ln=.27+.03*r.uniform(-1,1); q=grow(H,p+n*.006,n*.3+np.array([s*.2,-.5,.15]),ln,10,lambda a,t,s=s: np.array([s*.05*(1-2.4*t),-1,-.10*t]),lambda t:.011+.005*np.sin(t*3),.5,keep=.008,wobble=.0016,seed=40+j); cards.append(card(q,r.uniform(.020,.032),c,r.uniform(0,.8),.14,3,.04,r.uniform(-.1,.15),(.8,1,.2)))
    # A few fine hairs at the neck.
    for j in range(8): az=np.pi+r.uniform(-.8,.8); p,n=H.hit([np.sin(az),-.60,np.cos(az)]); q=grow(H,p+n*.002,n*.3+np.array([0,.6,0]),.10,6,lambda a,t:tie-a,lambda t:.005,.4); cards.append(card(q,.03,c,r.uniform(0,.8),.15,3,.1,-.2,(.5,1,.6)))
    out['hair']=finish(cards,'hair')
    # A red ribbon.
    T=np.array([0,.25,-1.]); T/=np.linalg.norm(T); a=np.linspace(0,2*np.pi,20,endpoint=False); x=np.array([1.,0,0]); y=np.cross(T,x); ln=tie+T*.004+(np.cos(a)[:,None]*x+np.sin(a)[:,None]*y)*.028; ln=np.concatenate([ln,ln[:2]]); rb=[tubeline(ln,.011,8,'ribbon',fold=lambda L_,q:1+.15*np.sin(q*3+L_*60))]
    for s in (1,-1):
        t=np.linspace(0,1,14); q=tie+T*.004+np.stack([s*(.026+.05*t),-.005-.24*t+.03*np.sin(t*4),-.02-.03*t+.018*np.sin(t*7+s)],1); u=np.linspace(-1,1,3); R=q[:,None]+np.array([.55,0,.83*s])*(u[None,:,None]*.014*(1+.4*t)[:,None,None]); pp=np.stack([np.broadcast_to(u*.014,(14,3)),np.broadcast_to((t*.24)[:,None],(14,3))],2); g=grid(R,False,p=pp); g.a['k']=np.full((len(g.V),1),kind('ribbon')); g=thicken(g,.002); del g.a['inner']; g.a['chain']=np.clip((tie[1]-g.V[:,1:2])/.5,0,1)+.001; rb.append(g)
    rb[0].a['chain']=np.zeros((len(rb[0].V),1)); out['ribbon']=join(*rb)
    for m in out.values(): W=np.zeros((len(m.V),15)); W[:,body.BONES.index('head')]=1; m.a['w']=W
    J['line']=line; J['tie']=tie; return out,H,tie
def man(B,J):
    H=Head(B,J); r=np.random.default_rng(7); c=H.c; out={}
    def line(V):
        D=V-c; az=np.arctan2(np.abs(D[:,0]),D[:,2]); el=np.arctan2(D[:,1],np.hypot(D[:,0],D[:,2])); low=np.interp(az,[0,.3,.55,.8,1.05,1.35,1.55,1.8,2.2,3.15],[.62,.64,.66,.42,.16,-.18,.08,.0,-.45,-.52]); return (el-low)*.11
    out['haircap']=cap(H,line,.008,H.hit([0,.25,-1])[0]); cards=[]
    for i in range(330):
        az=r.uniform(-np.pi,np.pi); el=np.arcsin(r.uniform(-.45,1)); d=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]); p,n=H.hit(d); g=line(p[None])[0]
        if g<.002: continue
        top=np.clip((el-.25)/.6,0,1); front=np.clip(d[2],0,1)*top; ln=.045+.060*top+.03*front; flow=lambda a,t,x=p[0]: np.array([x*1.2+.15,.25-.5*t,-1.0]); up=.35+.9*front
        q=grow(H,p+n*.001,n*up+np.array([d[0]*.2,.1,-.5+.35*front]),ln,5,flow,lambda t,f=front,tp=top:(.002+.014*tp+.018*f)*np.sin(min(1,t*1.5+.1)*np.pi*.62),.55,keep=.004,wobble=.0018,seed=i); cards.append(card(q,r.uniform(.026,.040),c,r.uniform(0,.8),.18,3,.2,r.uniform(-.3,.2),(.7,1,.25)))
    out['hair']=finish(cards,'hair')
    # The beard.
    mouth=body.joint(J['V'],'joint-mouth'); chin=H.m.V[(np.abs(H.m.V[:,0])<.01)&(H.m.V[:,1]<mouth[1]-.02)&(H.m.V[:,1]>mouth[1]-.10)]; 
    lips=J['lips']
    def jaw(V):
        ax=np.abs(V[:,0]); z=V[:,2]; lipy=lips['y']; lipz=lips['z']; lx=lips['x']
        cheek=np.interp(ax,[0,.02,.045,.065,.085,.10,.13],[lipy+.034,lipy+.032,lipy+.014,lipy+.020,lipy+.052,lipy+.10,lipy+.14])-V[:,1]
        under=V[:,1]-np.interp(z,[lipz-.20,lipz-.13,lipz-.07,lipz-.03],[lipy-.02,lipy-.072,lipy-.085,lipy-.115])
        ear=np.minimum(z-(lips['ear']+.026),.104-ax+.35*(z-lips['ear']-.03))
        y_=V[:,1]; cheek=np.where(y_>lipy+.050,np.minimum(lipy+.150-y_,(lips['ear']+.060)-z),cheek)
        mouth_=np.sqrt((ax/(lx+.004))**2+((V[:,1]-lipy)/.0145)**2)-1; gap=np.sqrt((ax/.011)**2+((V[:,1]-(lipy-.022))/.005)**2)-1
        return np.minimum.reduce([cheek,under,ear,mouth_*.013,np.where(ax<.030,lipy+.034-y_,9)])
    b=H.m; f=soften(b,jaw(b.V),1); m=cut(b,f+.004); g=jaw(m.V); m=m.smooth(2); m.V=m.V+m.normals()*(.0015+.010*np.clip(g/.022,0,1)*np.clip((lips['y']+.03-m.V[:,1])/.05,.35,1))[:,None]; m.a['edge']=g[:,None]; m.a['dir']=m.V-c; m.a['p']=np.stack([m.V[:,0]+m.V[:,2]*np.sign(m.V[:,0])*-.7,m.V[:,1]],1); m.a['k']=np.full((len(m.V),1),kind('beardcap')); out['beardcap']=m
    cards=[]; pts=H.m.V; g=jaw(pts); ok=np.nonzero((g>.004)&~((np.abs(pts[:,0])<.020)&(pts[:,1]>lips['y']+.012)))[0]
    for i in r.choice(ok,190):
        p,n,_=H.near(pts[i]+r.normal(0,.003,3)); low=np.clip((lips['y']+.02-p[1])/.07,0,1); ln=.018+.030*low; q=grow(H,p+n*.001,n*.7+np.array([0,-.8,.1]),ln,4,lambda a,t:np.array([-a[0]*3.0,-1,.05]),lambda t,l=low:.004+.008*l*t,.5,keep=.002,wobble=.001,seed=int(i)); cards.append(card(q,r.uniform(.017,.027),c,r.uniform(0,.85),.13,3,.2,r.uniform(-.25,.2),(.8,1,.3)))
    out['beard']=finish(cards,'beard')
    for m in out.values(): W=np.zeros((len(m.V),15)); W[:,body.BONES.index('head')]=1; m.a['w']=W
    J['line']=line; J['jaw']=jaw; return out,H,None
