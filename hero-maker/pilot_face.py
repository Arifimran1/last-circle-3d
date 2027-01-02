"""Head of the Storm Pilot, for the studio."""
import numpy as np, body, shade, studio as st
from cloth import first_uv,mask,landmarks,sample
from shade import rgb,mix,step,fbm,noise
BASE=dict(gender='female',race={'caucasian':.62,'asian':.28,'african':.10},muscle=.56,weight=.42,proportions=1.0,height=.70,cup=.5,firm=.85,tall=2.52,head_back=.045,details={
  'head/head-oval':.55,'head/head-fat-decr':.25,'head/head-scale-horiz-decr':.10,'*cheek/cheek-bones-incr':.55,'*cheek/cheek-volume-decr':.30,'*cheek/cheek-inner-decr':.2,
  'nose/nose-scale-horiz-decr':.55,'nose/nose-point-width-decr':.45,'nose/nose-width3-decr':.45,'nose/nose-width2-decr':.3,'nose/nose-point-up':.25,'nose/nose-flaring-decr':.5,'nose/nose-hump-decr':.45,'nose/nose-scale-vert-decr':.15,'nose/nose-volume-decr':.2,
  'mouth/mouth-lowerlip-volume-incr':.45,'mouth/mouth-upperlip-volume-incr':.40,'mouth/mouth-upperlip-height-incr':.12,'mouth/mouth-lowerlip-height-incr':.12,'mouth/mouth-cupidsbow-incr':.3,'mouth/mouth-angles-up':.35,'mouth/mouth-scale-horiz-decr':.12,
  '*eyes/eye-scale-incr':.65,'*eyes/eye-height2-decr':.16,'*eyes/eye-height1-decr':.05,'*eyes/eye-height3-decr':.05,'*eyes/eye-corner2-up':.35,'*eyes/eye-bag-decr':.8,
  'chin/chin-width-decr':.55,'chin/chin-bones-decr':.45,'chin/chin-triangle':.25,'chin/chin-prominent-incr':.12,'chin/chin-height-decr':.1,'eyebrows/eyebrows-angle-up':.15,'eyebrows/eyebrows-trans-up':.15,'forehead/forehead-scale-vert-decr':.1,
  'neck/measure-neck-circ-decr':.35,'neck/neck-scale-vert-incr':.25,'torso/measure-waist-circ-decr':.5,'torso/measure-shoulder-dist-decr':.12,'hip/hip-scale-horiz-incr':.18,'legs/measure-thigh-circ-decr':.12})
SKIN=dict(skin=rgb(222,166,132),lips=rgb(172,66,62),hair=rgb(98,33,12),brow=rgb(62,28,14),iris=(rgb(36,92,88),rgb(112,170,146)))
def head(spec,level=3,low=1.90,colors=SKIN,hairline=None):
    V0=body.shape(spec); V,J=body.pose(V0,spec); J['V']=V; landmarks(J,V); v,uv,F,FT,G,names=body.base(); Q=F[G==names.index('body')]; u=first_uv(); ins=sample(mask('inside-mouth'),u); keep=(V[Q][:,:,1]>low).all(1)&(np.abs(V[Q][:,:,0])<.17).all(1)&~((ins[Q]>.5).all(1)); Q=Q[keep]; us=np.unique(Q); m=-np.ones(len(V),int); m[us]=np.arange(len(us)); return V[us],m[Q],u[us],J,V
def paint(P,N,uv,J,c,woman=True,freckles=.0,ao=None):
    L=J['lips']; n=len(P); big=fbm(P,16,4,1); fine=fbm(P,150,3,2); pore=noise(P,1300,5)
    def spot(at,r): return np.exp(-(((P-np.asarray(at))/np.asarray(r))**2).sum(1))
    col=c['skin'][None]*(.965+.05*big+.03*fine)[:,None]; red=np.zeros(n)
    for s in (1,-1): red+=spot([s*.060,L['y']+.050,L['z']-.050],[.030,.024,.05])*.24+spot([s*.110,2.20,L['ear']],[.02,.05,.05])*.14
    red+=spot(J['nose'],[.020,.016,.03])*.20+spot([0,L['y']-.055,L['z']-.02],[.03,.02,.04])*.07; col=col*np.stack([np.ones(n),1-.46*red,1-.42*red],1)
    if freckles: a=noise(P,520,11); f=np.clip((a-.78)*6,0,1)*np.exp(-((P[:,1]-L['y']-.065)/.032)**2)*np.exp(-(P[:,0]/.085)**2)*(P[:,2]>L['z']-.09); col=mix(col,col*np.array([[.72,.52,.40]]),f*freckles)
    rough=.46-.08*spot(J['nose'],[.03,.03,.04])+.05*(fine-.5)
    for s,k in (('l',1),('r',-1)):
        e,r=J['eye_'+s]; R=P-e; x=R[:,0]*k; d=np.linalg.norm(R,axis=1); f=R[:,2]>0
        # Soft brown and copper shadow on the lid, darker towards the outside.
        lid=np.exp(-(((x-.004)/.027)**2+((R[:,1]-.0155)/.0085)**2))*f; col=mix(col,col*np.array([[.72,.50,.42]]),lid*.70); out=np.exp(-(((x-.026)/.012)**2+((R[:,1]-.010)/.009)**2))*f; col=mix(col,col*np.array([[.52,.34,.30]]),out*.55)
        under=np.exp(-((x/.026)**2+((R[:,1]+.021)/.006)**2))*f; col=mix(col,col*np.array([[.90,.80,.80]]),under*.25)
        rim=np.clip(1.25-(d-r)/.0020,0,1)*(R[:,2]>.004); up=R[:,1]>-.0005; col=mix(col,np.array([[.05,.03,.028]]),np.clip(rim*np.where(up,1.0,.45),0,1)); wing=np.exp(-(((x-.0275)/.0085)**2+((R[:,1]-.0055-.42*(x-.021))/.0019)**2))*(x>.018)*f; col=mix(col,np.array([[.05,.03,.028]]),np.clip(wing*1.0,0,.72))
        water=np.exp(-(((x+.030)/.004)**2+((R[:,1]+.001)/.003)**2))*f; col=mix(col,rgb(214,130,120)[None],water*.6)
    lip=step(.15,.60,sample(mask('lips'),uv)); wr=noise(np.stack([P[:,0]*800,P[:,1]*50],1),1.,4); lc=c['lips'][None]*(.94+.10*wr)[:,None]*(1+.14*np.clip((L['y']-P[:,1])/.012,0,1))[:,None]; col=mix(col,lc,lip*.90); crease=np.exp(-((P[:,1]-L['y'])/.0013)**2)*(np.abs(P[:,0])<L['x']*.98)*(P[:,2]>L['z']-.05); col=mix(col,col*.35,crease*.34); rough=rough-.14*lip
    return col,np.clip(rough,.2,.7),lip,pore
def brow_strands(V3,Fq,J,c,seed=5,n=420):
    """Every hair of the brows, on the skin."""
    from mathutils.bvhtree import BVHTree
    bv=BVHTree.FromPolygons(V3.tolist(),Fq.tolist()); r=np.random.default_rng(seed); out=[]; X=np.array([-.026,-.014,.003,.019,.032,.043]); Y=np.array([.0255,.0285,.0340,.0375,.0345,.0285]); W=np.array([.0034,.0045,.0046,.0036,.0021,.0007]); A=np.array([1.15,.70,.30,.05,-.35,-.52]); e0=J['eye_l'][0]
    for s in (1,-1):
        for i in range(n):
            t=r.uniform(-.026,.042); w=np.interp(t,X,W); o=r.uniform(-1,1); a=np.interp(t,X,A)+r.normal(0,.10)-o*.30; L=r.uniform(.0060,.0100); p=np.array([s*(abs(e0[0])+t),e0[1]+np.interp(t,X,Y)+o*w,0.]); pts=[]
            for q in np.linspace(0,1,5):
                aa=a-.40*q; x=p+np.array([s*np.cos(aa),np.sin(aa),0])*L*q; h=bv.ray_cast([x[0],x[1],1.],[0,0,-1]); 
                if h[0] is None: break
                pts.append(np.array(h[0])+np.array(h[1])*(.0002+.0010*np.sin(q*2.2)))
            if len(pts)==5: out.append(pts)
    return np.array(out)
def lashes(V,J,seed=3,n=95):
    """Eyelashes along the edge of both lids."""
    r=np.random.default_rng(seed); out=[]
    for s in 'lr':
        e,R=J['eye_'+s]; k=1 if s=='l' else -1
        for part,sign,ln in (('1',1,.0125),('2',-1,.0055)):
            m=V[body.members(f'helper-{s}-eyelashes-{part}')]; d=np.linalg.norm(m-e,axis=1); root=m[d<np.percentile(d,45)]; x=(root[:,0]-e[0])*k; up=root[:,1].mean()>e[1]; sg=1 if up else -1; L0=.0140 if up else .0040; o=np.argsort(x); x=x[o]; root=root[o]; c1=np.polyfit(x,root[:,1],3); c2=np.polyfit(x,root[:,2],3); lo,hi=x.min(),x.max()
            for i in range(n if up else n//2):
                t=r.uniform(0,1); q=lo+(hi-lo)*t; p=np.array([e[0]+k*q,np.polyval(c1,q),np.polyval(c2,q)]); rad=p-e; rad/=np.linalg.norm(rad); L=L0*(.55+.55*t)*r.uniform(.8,1.1); side=np.array([k*(.9*(t-.38)+r.normal(0,.10)),0,0]); d0=np.array([0,sg*.10,.9])+rad*.4+side; d1=np.array([0,sg*1.25,.5])+side*1.3; pts=[p]; 
                for j in range(1,6): f=j/5; d=d0*(1-f)+d1*f; d/=np.linalg.norm(d); pts.append(pts[-1]+d*L/5)
                out.append(pts)
    return np.array(out)
def eye(J,s,c,look=(0,0)):
    """An eye ball with a clear, curved front."""
    e,R=J['eye_'+s]; R=R*.975; nT,nP=90,160; th=np.linspace(0,1.5,nT)**1.0; ph=np.linspace(0,2*np.pi,nP,endpoint=False); T,Ph=np.meshgrid(th,ph,indexing='ij'); D=np.stack([np.sin(T)*np.cos(Ph),np.sin(T)*np.sin(Ph),np.cos(T)],-1); ry,rx=look; M=body.rot([0,1,0],ry)@body.rot([1,0,0],rx); iris=.515; pup=.20
    a=T; fib=noise(np.stack([Ph.ravel()*10,a.ravel()*5],1),1.,4)*.5+noise(np.stack([Ph.ravel()*34,a.ravel()*10],1),1.,8)*.5; fib=fib.reshape(T.shape); t=np.clip((a-pup)/(iris-pup),0,1); col=c['iris'][0]*(1-t[...,None])+c['iris'][1]*t[...,None]; col=mix((c['iris'][1]*1.05)[None],c['iris'][0][None],np.clip(t*1.1+.55*(fib-.5),0,1).ravel()).reshape(*T.shape,3); ring=step(iris-.10,iris-.005,a); col=col*(1-.82*ring[...,None]); gold=np.exp(-((a-pup-.05)/.05)**2); col=col+gold[...,None]*np.array([.20,.12,.02])*(fib[...,None]); pu=1-step(pup-.015,pup+.015,a); col=col*(1-pu[...,None])+np.array([.006,.006,.008])*pu[...,None]; white=mix(rgb(232,226,220)[None],rgb(206,150,140)[None],(step(.72,1.25,a)*.55).ravel()).reshape(*T.shape,3); w=step(iris-.012,iris+.03,a)[...,None]; col=col*(1-w)+white*w
    dent=np.where(a<iris,-.10*(1-(a/iris)**2),0)*R; P=e+(D*(R+dent)[...,None])@M.T; idx=np.arange(nT*nP).reshape(nT,nP); n2=np.roll(idx,-1,1); F=np.stack([idx[:-1],idx[1:],n2[1:],n2[:-1]],-1).reshape(-1,4)
    bulge=np.where(a<iris+.06,.075*(1-(a/(iris+.06))**2)**1,0)*R; C=e+(D*(R*1.006+bulge)[...,None])@M.T; return P.reshape(-1,3),F,col.reshape(-1,3),C.reshape(-1,3)
def eyes(J,c,look=(0,0)):
    import bpy
    mt=st.material('eye',rough=.45,use_tint=True,spec=.2); cl=bpy.data.materials.new('cornea'); cl.use_nodes=True; nt=cl.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); mx=nt.nodes.new('ShaderNodeMixShader'); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); gl=nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.02; fr=nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.38; nt.links.new(fr.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(gl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs['Surface'])
    for s in 'lr': P,F,col,C=eye(J,s,c,look); st.add_mesh('eye',P,F,mt,color=col); st.add_mesh('cornea',C,F,cl)
def build(spec,level=3,colors=SKIN,freckles=.35,low=1.90):
    V,Q,u,J,Vall=head(spec,level,low); V3,F3,A=st.subsurf(V,Q,level,dict(uv=u)); n=np.cross(V3[F3[:,2]]-V3[F3[:,0]],V3[F3[:,3]]-V3[F3[:,1]]); N=np.zeros_like(V3); [np.add.at(N,F3[:,i],n) for i in range(4)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); col,ro,lip,pore=paint(V3,N,A['uv'],J,colors,True,freckles); V3=V3+N*((pore-.5)*.00010-lip*noise(np.stack([V3[:,0]*700,V3[:,1]*40],1),1.,4)*.0003)[:,None]
    mt=st.material('skin',sss=.22,sss_scale=.028,use_tint=True,use_rough=True,spec=.45,bump=('noise',520,.10,.0006)); st.add_mesh('skin',V3,F3,mt,color=col,rough=ro); eyes(J,colors); st.strands('brow',brow_strands(V3,F3,J,colors),.00030,st.hair_material(colors['brow'],.4,.1)); st.strands('lash',lashes(Vall,J),.00034,st.hair_material((.05,.035,.03),.4,.05),.1); return J,V3,F3
def lights(y=2.15):
    st.light((1.1,y+.75,1.7),(0,y,0),1.1,46,(1,.95,.90)); st.light((-1.5,y+.1,1.5),(0,y,0),1.6,10,(.80,.90,1)); st.light((-1.5,y+.7,-1.3),(0,y,0),(.5,1.4),70,(.62,.80,1)); st.light((1.6,y+.5,-1.2),(0,y,0),(.5,1.4),52,(1,.72,.50)); st.light((0,y-1.0,1.3),(0,y,0),1.0,5,(1,.9,.85))
if __name__=='__main__':
    import sys; from PIL import Image; import copy
    O='/home/claude/hero/out/'; ims=[]
    for k,(e,t) in enumerate((((0,2.20,2.6),(0,2.185,0)),((1.45,2.22,2.15),(0,2.185,0)))):
        st.reset((760,900),40); J,_,_=build(BASE); lights(); st.camera(e,t,135); st.shoot(O+f'pf{k}.png'); ims.append(Image.open(O+f'pf{k}.png').convert('RGB'))
    im=Image.new('RGB',(1520,900)); [im.paste(x,(i*760,0)) for i,x in enumerate(ims)]; im.save(O+'pf.png')
