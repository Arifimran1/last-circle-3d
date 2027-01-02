"""The studio picture of the Storm Pilot."""
import numpy as np, sys, time, os, pickle, bpy, body, pilot, pilot_face as pf, pilot_hair as ph, studio as st, shade, hair
from parts import *
from shade import rgb,mix,step,fbm,noise,line,cells
from PIL import Image
O='/home/claude/hero/out/'; SF,WIND,TURB=46,5.0,2.5; WAY=lambda q: (8.5,3.6,-3.5+9*np.sin(q*.24)); WN=0; RNG=np.random.default_rng(1)
def dense(m,times,sm=2):
    for _ in range(times): m=divide(m,1).smooth(sm,.45)
    return m
def leather_points(R,base,worn,wear=.5,seed=0):
    n=fbm(R,13,4,2+seed); w=fbm(R,46,3,9+seed); g=fbm(R,210,3,4+seed); a,b=cells(R,190,5+seed); gr=np.clip((b-a)*2.0,0,1); c=mix(base[None],worn[None],np.clip((n-.50)*2.6,0,1)*wear); c=c*(.90+.14*w+.08*g)[:,None]*(1-.10*(1-gr))[:,None]; return c,.42+.16*(w-.5)+.10*(1-gr),gr*.00028+g*.00035+w*.0006
def scarf(neck,head_at):
    """Two long ends in a real wind."""
    def make():
        from scipy.interpolate import CubicSpline
        ms=[]; ways=([(.050,.018,-.050),(.17,.050,-.14),(.36,.120,-.24),(.58,.095,-.33),(.80,-.040,-.39),(1.02,-.085,-.45),(1.24,.020,-.52),(1.40,.110,-.56)],[(.045,-.012,-.060),(.14,-.045,-.13),(.30,-.150,-.20),(.50,-.270,-.26),(.72,-.285,-.32),(.92,-.215,-.38),(1.06,-.220,-.42)])
        for k,(way,w0) in enumerate(zip(ways,(.25,.21))):
            W=np.array(way)*[.76,1,1]+neck; q=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(W,axis=0),axis=1))]); cs=CubicSpline(q,W); ln=q[-1]; cols,rows=44,int(ln/.0068); u=np.linspace(-.5,.5,cols); P=[];PP=[]
            for i in range(rows):
                t=i/(rows-1); c=cs(t*ln); T=cs(t*ln,1); T/=np.linalg.norm(T); tw=.55*np.sin(t*5.2+k*1.9)+.35*np.sin(t*9.0+1+k)-.15; up=np.array([0,1.,0])-T*T[1]; up/=np.linalg.norm(up); sd=np.cross(T,up); wd_=np.cos(tw)*up+np.sin(tw)*sd; nn=np.cross(T,wd_); op=min(1,t*3.2)**.8; wd=(.060+(w0-.060)*op); pl=.026*(1-op*.72); fold=pl*np.sin(u*(26-8*op)+k+t*3)+.5*pl*np.sin(u*41+t*7+2)+op*.020*np.sin(t*15+u*2.4+k*2)+op*.010*np.sin(t*29-u*4); curl=.022*op*np.sin(t*4+k)*(u*2)**2; P.append(c+np.outer(u*wd,wd_)+np.outer(fold+curl,nn)); PP.append(np.stack([u*w0,np.full(cols,t*ln)],1))
            m=grid(np.array(P),False,p=np.array(PP),t=np.repeat(np.linspace(0,1,rows),cols)[:,None]); m.a['ln']=np.full((len(m.V),1),ln); m.a['which']=np.full((len(m.V),1),float(k)); ms.append(m)
        m=join(*ms); far=Mesh(np.array([[9.,9,9],[9.1,9,9],[9,9.1,9]]),np.array([[0,1,2]])); pin=np.clip(1-m.a['t'][:,0]*26,0,1); r=drape(m,far,np.maximum(pin,.03),frames=16,grow=.045,stiff=16,bend=.06,mass=.15,thick=.004,gravity=.06,air=3); return r.smooth(3,.4)
    return cached('p_scarf',(np.round(neck,3).tolist(),22),make)
def fur(m,n,length,color,seed=3,curl=.005,droop=.5):
    r=np.random.default_rng(seed); T=m.V[m.F]; ar=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1); f=r.choice(len(ar),n,p=ar/ar.sum()); u=r.random((n,2)); u=np.where(u.sum(1,keepdims=True)>1,1-u,u); w=np.stack([1-u.sum(1),u[:,0],u[:,1]],1); p=(T[f]*w[:,:,None]).sum(1); N=(m.normals()[m.F[f]]*w[:,:,None]).sum(1); N/=np.linalg.norm(N,axis=1,keepdims=True); ph_=fbm(p,45,2,1)*25; a=np.cross(N,[.3,1,.2]); a/=np.linalg.norm(a,axis=1,keepdims=True); b=np.cross(N,a); L=length*r.uniform(.6,1.1,n)*(.75+.5*fbm(p,30,2,7)); t=np.linspace(0,1,8); P=p[:,None]+N[:,None]*(t[None,:,None]*L[:,None,None]*(1-.25*t[None,:,None])); P+=a[:,None]*(np.sin(ph_[:,None]+t*6)*curl*t)[...,None]+b[:,None]*(np.cos(ph_[:,None]*1.3+t*6)*curl*t)[...,None]+np.array([0,-1,0])*(droop*L[:,None]*t**2)[...,None]*.5; P+=r.normal(0,.0012,(n,1,3))*t[None,:,None]; st.strands('fur',P,.00034,st.hair_material(color,.45,.14),.35)
def scene(size,samples,parts_only=None):
    o,B,J,V=pilot.build(); move,G=pilot.full_pose(J); H=hair.Head(B,J); gg,strap=ph.goggles(H); R,H=ph.groom(B,J,strap,n=80000); A,t=G['head']; hd=lambda P: P@A.T+t
    st.reset(size,samples); C=pf.SKIN
    # Head and neck. The neck bends with the spine.
    Vq,Q,u,J2,Vall=pf.head(pilot.S,3,1.93); n0=len(Vq); W=pilot.WF; idx=np.unique(body.base()[2][body.base()[4]==body.base()[5].index('body')]); 
    from scipy.spatial import cKDTree
    k=cKDTree(Vall[:13380]).query(Vq)[1]; V3,F3,a3=st.subsurf(Vq,Q,3,dict(uv=u,w=W[k])); n=np.cross(V3[F3[:,2]]-V3[F3[:,0]],V3[F3[:,3]]-V3[F3[:,1]]); N=np.zeros_like(V3); [np.add.at(N,F3[:,i],n) for i in range(4)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); col,ro,lip,pore=pf.paint(V3,N,a3['uv'],J2,C,True,.34); under=ph.hairline(H)(V3); col=mix(col,C['hair'][None]*.8,step(.000,.012,under)*(V3[:,1]>2.1)*.9); V4=V3+N*((pore-.5)*.00009-lip*noise(np.stack([V3[:,0]*700,V3[:,1]*40],1),1.,4)*.00025)[:,None]; V4=move(V4,a3['w'])
    st.add_mesh('skin',V4,F3,st.material('skin',sss=.22,sss_scale=.028,use_tint=True,use_rough=True,spec=.45,bump=('noise',520,.09,.0006)),color=col,rough=ro)
    em=st.material('eye',rough=.45,use_tint=True,spec=.2)
    # The eyes look into the camera.
    bs=pf.brow_strands(V3,F3,J2,C); ls=pf.lashes(Vall,J2); rs=lambda X: hd(X.reshape(-1,3)).reshape(X.shape)
    ec=(J2['eye_l'][0]+J2['eye_r'][0])/2; dv=np.linalg.solve(A,(np.array([.34,2.20,3.2]) if os.environ.get('GAZE')=='face' else np.array([.22,1.30,7.5]))-hd(ec[None])[0]); dv/=np.linalg.norm(dv); gaze=(np.arctan2(dv[0],dv[2]),-np.arcsin(dv[1])); print('gaze',np.round(gaze,3)); keep=st.add_mesh; st.add_mesh=lambda nm,P,F,m_,**kw: keep(nm,hd(P),F,m_,**kw); pf.eyes(J2,C,gaze); st.add_mesh=keep
    st.strands('brow',rs(bs),.00030,st.hair_material(C['brow'],.4,.1)); st.strands('lash',rs(ls),.00032,st.hair_material((.05,.035,.03),.4,.05),.1); st.strands('hair',rs(R),.00042,st.hair_material(C['hair'],.30,.11),.10)
    brass=st.material('brass',(.78,.55,.28),.26,1,bump=('noise',60,.10,.002)); pad=st.material('pad',(.17,.09,.06),.5,bump=('noise',150,.30,.002)); lens=st.material('lens',(.06,.26,.28),.05,.6,coat=1,coat_rough=.02)
    for n_,m in gg.items(): st.add_mesh(n_,hd(m.V),m.F,lens if n_[:4]=='lens' else pad if n_[:3] in('pad','gst') else brass)
    def cloth(name,m,times,fn,mat):
        m.a['rest']=m.V.copy(); m.a['skin_']=m.a['w']; d=dense(m,times); Vp=move(d.V,d.a['w']); col,ro,h=fn(d.a['rest'],d); t_=Mesh(Vp,d.F); t_=t_.smooth(2,.4); Vp=t_.V+t_.normals()*np.asarray(h)[:,None]; st.add_mesh(name,Vp,d.F,mat,color=col,rough=ro); return Vp
    lm=st.material('leather',use_tint=True,use_rough=True,bump=('cells',260,.16,.0012),bump2=('noise',90,.16,.003),coat=.10,coat_rough=.35); jm=st.material('jacket',use_tint=True,use_rough=True,bump=('cells',230,.20,.0012),bump2=('noise',70,.22,.004),coat=.30,coat_rough=.30); sm=st.material('suit',use_tint=True,use_rough=True,coat=.07,coat_rough=.34,bump=('noise',420,.10,.0008))
    red,dark,cream,brown=rgb(132,16,26),rgb(58,10,16),rgb(226,208,176),rgb(74,42,28)
    def suit(R_,d):
        x,y,z=R_.T; az=np.abs(np.arctan2(x,z)); torso=(d.a['arm'].sum(1)<.3)&(y>1.2); c=red[None]*(.90+.14*fbm(R_,9,4,1)+.06*fbm(R_,120,3,3))[:,None]; ro=.52+.10*(fbm(R_,30,3,4)-.5); h=fbm(R_,70,3,5)*.0006; sx=np.sign(x); lx=np.abs(x)-np.interp(y,[.55,1.2],[.205,.125]); a2=np.abs(np.arctan2(lx,z+.01)); leg=y<1.16
        # Dark panels at the sides, and thin seams beside them.
        side=np.where(torso,step(1.15,1.20,az)*(1-step(1.95,2.0,az)),np.where(leg,step(1.02,1.10,a2)*(1-step(2.05,2.12,a2))*(lx>0),0)); c=mix(c,dark[None]*(.9+.2*fbm(R_,110,3,3))[:,None],side); s=np.where(torso,np.maximum(line(az,1.14,.012,.004),line(az,2.01,.012,.004)),np.where(leg&(lx>0),np.maximum(line(a2,1.0,.030,.010),line(a2,2.14,.030,.010)),0))
        # Ribs above the knees.
        k=np.exp(-((y-.735)/.085)**4)*(z>0)*np.exp(-(lx/.085)**4)*(~torso); rib=np.sin(y*330)*.5+.5; c=mix(c,dark[None],k*.55); h=h+k*rib*.0032; s=np.maximum(s,line(np.abs(x),.0045,.0018,.0005)*torso*(z>0)*(y<1.95)); h=h-.0018*s; c=c*(1-.55*s)[:,None]; return c,ro,h
    cloth('suit',o['suit'],2,suit,sm)
    def jacket(R_,d):
        c,ro,h=leather_points(R_,cream,rgb(164,128,90),.75,1); ro=ro-.05; x,y,z=R_.T; tor=d.a['arm'].sum(1)<.35; S0,E0,W0,u_,l_=J['l']; on=np.where(d.a['arm'][:,0]>d.a['arm'][:,1],1.,-1.); S1=np.stack([on*S0[0],np.full(len(x),S0[1]),np.full(len(x),S0[2])],1); D1=(W0-S0)/np.linalg.norm(W0-S0); D1=np.stack([on*D1[0],np.full(len(x),D1[1]),np.full(len(x),D1[2])],1); tl=((R_-S1)*D1).sum(1); arm_=~tor; an=np.arctan2(z-S0[2],((R_-S1)*np.stack([on*-D1[:,1],on*D1[:,0]*on*0+np.abs(D1[:,0]),0*x],1)).sum(1))
        # Folds: around the elbow, above the cuff, and where the jacket meets the waist.
        q=np.stack([tl*30+np.sin(an*2+on)*1.3,an*1.5+on*9,0*tl],1); fold=(fbm(q,1.,3,6)-.5); near=np.exp(-((tl-u_)/.085)**2)+.85*np.exp(-((tl-u_-l_+.10)/.07)**2)+.28; h=h+arm_*fold*near*.016; q=np.stack([x*9,y*34+np.sin(x*13)*1.2,z*9],1); h=h+tor*(fbm(q,1.,3,8)-.5)*(.007*np.exp(-((y-1.58)/.06)**2)+.0010)
        back=z<0; az=np.abs(np.arctan2(x,z)); s=np.maximum.reduce([line(np.abs(x),0,.0055,.0022)*back*tor,line(y,1.850+.02*np.cos(x*9),.0055,.0022)*back*tor,line(az,1.55,.020,.009)*tor,line(tl,.030,.0055,.0022)*arm_,line(tl,u_+.085,.0055,.0022)*arm_])
        # Quilted shoulders.
        top=np.clip((y-1.825)/.02,0,1)*step(.085,.10,np.abs(x))*np.clip((.032-np.where(arm_,tl,0))/.01,0,1); a1=(x*1.0+y*.9+z*.5)/.030; a2=(x*-1.0+y*.9+z*.5)/.030; quilt=np.minimum(np.abs(a1%1-.5),np.abs(a2%1-.5)); hq=np.clip(quilt*2.4,0,1)**.5; h=h+top*(hq-1)*.0042; s=np.maximum(s,top*(1-np.clip(quilt/.05,0,1))*.8)
        stripe=np.maximum(line(tl,.200,.024,.0008),line(tl,.238,.009,.0008))*arm_*(on>0); c=mix(c,red[None]*(.95+.2*fbm(R_,60,3,2))[:,None],stripe); edge=np.maximum(line(tl,.184,.002,.0006),line(tl,.217,.002,.0006))*arm_*(on>0); s=np.maximum(s,edge); c=c*(1-.50*s)[:,None]; h=h-.0020*s; return c,ro,h
    cloth('jacket',o['jacket'],2,jacket,jm)
    def plain(base,worn,seed,wear=.5,stitch=None):
        def f(R_,d):
            c,ro,h=leather_points(R_,base,worn,wear,seed)
            if stitch and 'p' in d.a: p=d.a['p']; q=np.abs(np.abs(p[:,1])-stitch); ss=(q<.0011)*(np.abs((p[:,0]/.011)%1-.5)<.33); c=mix(c,rgb(206,176,128)[None],ss*.8); h=h+ss*.0005-.0008*line(q,0,.003,.001)*(1-ss)
            return c,ro,h
        return f
    for n_,m in o.items():
        if n_ in('suit','jacket','collar'): continue
        if 'buckle' in n_ or 'button' in n_: st.add_mesh(n_,move(m.V,m.a['w']),m.F,brass); continue
        if n_.startswith('bcuff'): v=Mesh(move(m.V,m.a['w']),m.F); st.add_mesh(n_,v.V,v.F,pad); fur(v,13000,.017,rgb(150,112,80),5); continue
        if n_.startswith('boot'):
            so=(m.a['k'][:,0]==kind('sole')); cloth(n_,m,1,plain(rgb(66,36,24),rgb(128,84,56),3,.6),lm); continue
        half=dict(cross=.008,waist=.020,belt=.014).get(n_,.0085 if n_.startswith(('thigh','bstrap','bankle')) else None); cloth(n_,m,0 if n_.startswith('glove') else 2 if n_.startswith(('zip','strap','cross')) else 1,plain(brown,rgb(140,92,62),2,.5,half),lm)
    fc=Mesh(move(o['collar'].V,o['collar'].a['w']),o['collar'].F); st.add_mesh('collar',fc.V,fc.F,pad); fur(fc,46000,.024,rgb(122,82,54),3,.006)
    # A small badge with a bolt on the chest.
    at,ax=on_surface(Mesh(o['jacket'].V,o['jacket'].F),[.135,1.742,0],[.10,0,1]); at=at+ax[:,2]*.0045; bd=dome(.021,at,ax,.18,'gold',n=40,k=6); z=np.array([[.004,.013],[-.007,.000],[-.001,.000],[-.005,-.013],[.007,.002],[.001,.002]]); pl=[at+ax@np.array([a*1.15,b*1.15,.0044]) for a,b in z]+[at+ax@np.array([a*1.15,b*1.15,.0070]) for a,b in z]; fcs=[[6,7,8],[6,8,11],[8,9,10],[8,10,11]]+[[i,(i+1)%6,(i+1)%6+6] for i in range(6)]+[[i,(i+1)%6+6,i+6] for i in range(6)]; bolt=Mesh(np.array(pl),np.array(fcs)); 
    for q,mt in ((bd,brass),(bolt,st.material('bolt',(.60,.05,.07),.3,.3,coat=.6))): q.a['w']=np.zeros((len(q.V),1)); w=pilot.stiff(Mesh(q.V,q.F),B,at).a['w']; st.add_mesh('badge',move(q.V,w),q.F,mt,smooth=q is bd)
    # Scarf.
    nk=pilot.full_skin; A2,t2=G['neck_01']; nb=A2@J['neck']+t2; rings=[]; Bp=Mesh(move(B.V,B.a['w']),B.F); pts=divide(Mesh(Bp.V,Bp.F),2).V; pts=pts[(np.abs(pts[:,0]-nb[0])<.10)&(pts[:,1]>nb[1]-.12)]
    for k_,(dy,lean,rad,add) in enumerate(((.040,.40,.022,.008),(.016,.52,.024,.014))):
        o_=nb+np.array([0,dy,.0]); c,r0,D,(n_,u_,v_)=outline(pts,o_,[0,1,lean],[1,0,0],.02,72,8); rr=r0+add+.005*np.sin(np.arange(72)*.5+k_*2); X=c+D*rr[:,None]; ln=o_+X[:,:1]*u_+X[:,1:]*v_; ln=np.concatenate([ln,ln[:4]]); fold=lambda L_,a,k_=k_: 1+.20*np.sin(a*4+L_*12+k_)+.10*np.sin(a*9-L_*21); rings.append(tubeline(ln,rad,36,'cloth',flat=1.25,fold=fold))
    sc=scarf(nb,None); sc2=thicken(dense(sc,1),.0025); teal=rgb(22,98,104); tm=st.material('scarf',use_tint=True,rough=.78,sheen=.35,bump=('weave',330,.14,.0006)); 
    p=sc2.a['p']; tip=(sc2.a['ln']-p[:,1:2])[:,0]; c=teal[None]*(.88+.24*fbm(sc2.V,14,3,2))[:,None]; gold=rgb(206,160,86); g=np.maximum.reduce([line(tip,.050,.012,.001),line(tip,.072,.004,.001),line(tip,.030,.004,.001)]); c=mix(c,gold[None],g); st.add_mesh('scarf',sc2.V,sc2.F,tm,color=c)
    for q in rings: st.add_mesh('wrap',q.V,q.F,tm,color=teal[None]*(.88+.24*fbm(q.V,14,3,2))[:,None])
    # Fringe at both ends.
    r=np.random.default_rng(4); fr=[]
    for a_ in (0,1):
        w_=np.nonzero(np.abs(sc.a['which'][:,0]-a_)<.1)[0]; q=sc.V[w_[-44:]]; d=q-sc.V[w_[-44*4:-44*3]]; d/=np.linalg.norm(d,axis=1,keepdims=True)
        for i in range(1500): f=r.uniform(0,43-.001); j=int(f); f-=j; p0=q[j]*(1-f)+q[j+1]*f; dd=d[j]*(1-f)+d[j+1]*f; s_=np.linspace(0,1,6)[:,None]; fr.append(p0+dd*s_*.048+np.array([0,-.012,0])*s_**2+r.normal(0,.0018,3)*s_)
    st.strands('fringe',np.array(fr),.0005,st.hair_material(teal*.55,.6,.08),.8)
    return G,J,B,move
def floor():
    """One sheet of dark paper that bends from the floor into the wall."""
    F=st.material('paper',(.060,.063,.075),.60,bump=('noise',9,.05,.01)); z=[9,2]; pr=[(9,0),(0,0),(-2.2,0)]+[(-2.2-1.6*np.sin(a),1.6*(1-np.cos(a))) for a in np.linspace(.08,np.pi/2,18)]+[(-3.8,4),(-3.8,9)]; P=np.array([[[x,b,a] for x in (-12,-4,0,4,12)] for a,b in pr],float); g=grid(P,False); st.add_mesh('paper',g.V,g.F,F)
def lamps(y=1.40):
    L=[st.light((2.5,3.2,2.5),(0,y+.35,0),.9,190,(1,.92,.83)),st.light((-2.9,1.8,2.9),(0,y,0),2.2,22,(.72,.85,1)),st.light((-1.9,2.7,-1.9),(0,y+.1,0),(.45,2.4),165,(.52,.75,1)),st.light((2.2,2.4,-1.7),(.1,y+.1,0),(.45,2.4),105,(1,.66,.42)),st.light((.3,1.0,-1.6),(.3,1.5,-3.8),1.1,120,(.62,.74,1)),st.light((0,.5,2.8),(0,1.9,0),1.2,7,(1,.9,.84))]
    for o in L: o.visible_camera=False
if __name__=='__main__':
    t=time.time(); nk=np.load(O+'nb.npy') if os.path.exists(O+'nb.npy') else None
    if nk is None: B,J,V=pilot.full_skin(pilot.S); _,G=pilot.full_pose(J); nk=G['neck_01'][0]@J['neck']+G['neck_01'][1]; np.save(O+'nb.npy',nk)
    scarf(nk,None); G,J,B,move=scene((800,1200),40); floor(); lamps(); hx=G['head'][0]@J['head']+G['head'][1]; np.save(O+'hx.npy',hx); bpy.ops.wm.save_as_mainfile(filepath='/home/claude/hero/out/pilot%s.blend'%('_face' if os.environ.get('GAZE')=='face' else '')); print('built in',round(time.time()-t))
