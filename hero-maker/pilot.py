"""Storm Pilot: cream leather jacket, deep red flight suit, slim harness, goggles and a scarf in the wind."""
import numpy as np, body, shade, sys, studio as st, pilot_face as pf, bpy
from parts import *
from shade import rgb,mix,step,fbm,noise
S=dict(pf.BASE); BI=body.BONES.index
NAMES,WF,_=body.weights()
def full_skin(spec,curl=.42):
    V0=body.shape(spec); V,J=body.pose(V0,spec,curl); B=body.base(); keep=B[4]==B[5].index('body'); Q=B[2][keep]; G=body.game_weights(); W=WF
    arm=np.stack([sum(W[:,NAMES.index(k+s)] for k in ['upperarm_','lowerarm_','hand_']+[f'{f}_0{n}_' for f in ['index','middle','ring','pinky','thumb'] for n in '123']) for s in 'lr'],1); hand=sum(W[:,NAMES.index(k+s)] for s in 'lr' for k in ['hand_']+[f'{f}_0{n}_' for f in ['index','middle','ring','pinky','thumb'] for n in '123'])
    # Cloth never shows the small shapes of the body below it.
    t=Mesh(V,np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]])); soft_=t.smooth(40,.5).V; k=step(1.55,1.62,V[:,1])*(1-step(1.86,1.92,V[:,1]))*step(.03,.07,V[:,2])*(1-np.clip(arm.sum(1)*2,0,1)); V=V*(1-k[:,None])+(soft_+[0,0,.006])*k[:,None]
    m=Mesh(V,np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]),w=W.copy(),arm=arm,hand=hand,uv0=first_uv()).clean(); J['V']=V; landmarks(J,V); J['Q']=Q; return m,J,V
def bindf(m,B): 
    bv=BVHTree.FromPolygons(B.V.tolist(),B.F.tolist()); W=np.zeros((len(m.V),B.a['w'].shape[1]))
    for i,p in enumerate(m.V):
        q,n,f,d=bv.find_nearest(p.tolist()); t=B.F[f]; a,b,c=B.V[t]; T=np.stack([b-a,c-a],1); uv=np.linalg.lstsq(T,np.array(q)-a,rcond=None)[0]; u=np.clip(np.array([1-uv.sum(),uv[0],uv[1]]),0,1); W[i]=(u/u.sum())@B.a['w'][t]
    m.a['w']=W; return m
def stiff(m,B,at=None,k=12): c=np.asarray(m.V.mean(0) if at is None else at); d=np.linalg.norm(B.V-c,axis=1); i=np.argsort(d)[:k]; m.a['w']=np.repeat(B.a['w'][i].mean(0)[None],len(m.V),0); return m
def build():
    B,J,V=full_skin(S); fine=divide(B,1); Q=divide(Mesh(B.V,B.F,arm=B.a['arm']),2); P=fine.V; arm=fine.a['arm']; tl=along(P,J,'l')[0]; tr=along(P,J,'r')[0]; L=J['l'][3]+J['l'][4]; X=np.abs(P[:,0]); out={}; A1=arm.sum(1)
    on_l=arm[:,0]>.5; on_r=arm[:,1]>.5
    def sleeve(t): return np.minimum(np.where(on_l,t-tl,1),np.where(on_r,t-tr,1))
    nY=J['neck'][1]
    # Flight suit.
    def suit():
        f=np.minimum.reduce([P[:,1]-.60,sleeve(.0),np.where(P[:,1]>1.62,.165-X,1),np.where(X<.15,nY+.018-.42*np.maximum(0,P[:,2]+.02)-P[:,1],1)]); m=cut(fine,f); m.V=m.V+m.normals()*.007; m=m.smooth(9); m.V=push_out(m.V,B,.006); return drape(m,B,np.where(m.border(),1.,0.),frames=26,grow=.026,stiff=16,bend=.35,thick=.004)
    su=cached('p_suit',(S,11),suit); su.a['k']=np.full((len(su.V),1),0.); out['suit']=su; solid=Mesh(su.V,su.F)
    # Jacket.
    opening=lambda y: np.interp(y,[1.5,1.60,1.75,1.88,1.98],[.050,.058,.080,.090,.085]); low=1.535
    def jacket():
        f=np.minimum.reduce([np.where(A1>.35,.3,P[:,1]-low),sleeve(L-.045),np.where(P[:,2]>0,X-opening(P[:,1]),1),np.where(X<.15,nY+.02-.35*np.maximum(0,P[:,2]+.02)-P[:,1],1)]); m=cut(fine,f); a=np.clip(m.a['arm'].sum(1),0,1); m.V=m.V+m.normals()*(.026-.008*a)[:,None]; m=m.smooth(34); m.V=push_out(m.V,B,np.where(m.a['arm'].sum(1)>.5,.014,.019)); m=m.smooth(4); b=m.border(); pin=np.where(b,1.,0.); return drape(m,join(Mesh(B.V,B.F),solid),pin,frames=34,grow=.062,stiff=22,bend=2.2,mass=.5,thick=.008)
    jk=cached('p_jacket',(S,11),jacket); A_=jk.matrix(); W=jk.a['w']
    for _ in range(30): W=(W+A_@W)/2
    jk.a['w']=W/W.sum(1,keepdims=True); out['jacket']=jk; jo=Mesh(jk.V,jk.F)
    fr=join(jo,solid); ys=np.linspace(low+.004,1.965,40)
    for s,x in (('l',1),('r',-1)): z=facing(fr,lambda y:x*(opening(y)-.012),lambda y:x*(opening(y)+.032),ys,9,lift=.010,thick=.008,rounds=18,curl=.003); out['zip_'+s]=bindf(z,B)
    hem=jk.V[(jk.a['arm'].sum(1)<.3)&(jk.V[:,1]<low+.07)]; out['hem']=bindf(band(np.concatenate([hem,Q.V[(np.abs(Q.V[:,1]-low)<.05)&(np.abs(Q.V[:,0])<.3)]]),[0,low+.012,0],[0,1,0],[0,0,1],.062,.011,rows=8,count=140,lift=.002,arc=(.30,2*np.pi-.30),soft=5),B)
    for s in 'lr':
        SH,_,W=J[s][:3]; d=(W-SH)/np.linalg.norm(W-SH); c=0 if s=='l' else 1; pts=jk.V[jk.a['arm'][:,c]>.5]; out['cuff_'+s]=bindf(band(np.concatenate([pts,Q.V[Q.a['arm'][:,c]>.5]]),SH+d*(L-.055),-d,[0,0,1],.062,.009,rows=8,lift=.002),B)
    # Fur collar: a soft roll, open in front.
    neck=Q.V[(Q.V[:,1]>nY-.10)&(np.abs(Q.V[:,0])<.12)]; cps=np.concatenate([neck,jk.V[(np.abs(jk.V[:,0])<.13)&(jk.V[:,1]>nY-.04)]]); out['collar']=bindf(band(cps,[0,nY+.022,-.012],[0,1,.42],[1,0,0],.090,.026,rows=10,count=120,lift=.004,flare=.018,arc=(np.pi*1.5+.42,np.pi*3.5-.42),soft=7,edge=.010),B)
    # Harness over the suit.
    sv=su.V[(su.a['arm'].sum(1)<.3)]; 
    for s,x in (('l',1),('r',-1)): yy=np.linspace(1.425,1.93,46); out['strap_'+s]=bindf(facing(solid,lambda y:x*(.040+.020*(y-1.33)),lambda y:x*(.062+.020*(y-1.33)),yy,4,lift=.002,thick=.004,rounds=4,curl=.0),B)
    yy=np.linspace(1.700,1.724,5); out['cross']=bindf(facing(solid,lambda y:-.088,lambda y:.088,yy,26,lift=.006,thick=.004,rounds=4,curl=0),B); at,ax=on_surface(out['cross'],[0,1.712,0],[0,0,1]); out['cbuckle']=stiff(join(ring_shape(.019,.0032,at+ax[:,2]*.003,ax,(1.15,.9),'gold',n=32,k=10,square=True),box([.006,.026,.005],at+ax[:,2]*.004,ax,.3,'gold',4)),B)
    wb=sv[(sv[:,1]>1.2)&(sv[:,1]<1.55)]; out['waist']=bindf(band(wb,[0,1.415,0],[.0,1,.05],[0,0,1],.050,.007,rows=6,count=120,lift=.002,soft=4),B); out['belt']=bindf(band(np.concatenate([wb,Q.V[(Q.V[:,1]<1.35)&(Q.V[:,1]>1.05)&(np.abs(Q.V[:,0])<.3)]]),[0,1.262,0],[.16,1,.10],[0,0,1],.038,.007,rows=6,count=120,lift=.006,soft=6),B)
    for n,y in (('waist',1.415),('belt',1.262)): at,ax=on_surface(out[n],[0,y,0],[0,0,1]); out[n+'_buckle']=stiff(join(ring_shape(.027 if n=='waist' else .024,.0042,at+ax[:,2]*.004,ax,(1.15,1),'gold',n=36,k=10,square=True),box([.008,.040,.006],at+ax[:,2]*.005,ax,.3,'gold',4)),B)
    def pouch(at,ax,sz): a,b,c=sz; return join(box([a,b,c],at+ax[:,2]*(c*.55)-ax[:,1]*b*.5,ax,.32,'leather',8),box([a*1.07,b*.46,c*1.12],at+ax[:,2]*(c*.57)-ax[:,1]*b*.16,ax,.38,'strap',8)),dome(.0075,at+ax[:,2]*(c*1.13)-ax[:,1]*b*.30,ax,.6,'gold',n=18,k=6)
    for i,(dv,sz) in enumerate((([-1,0,.25],(.082,.10,.040)),([-.9,0,-.45],(.070,.085,.036)),([1,0,-.1],(.080,.095,.040)))): at,ax=on_surface(out['belt'],[0,1.262-.16*dv[0]*.2,0],dv); a,b=pouch(at,ax,sz); out[f'pouch{i}']=stiff(a,B,at); out[f'pbutton{i}']=stiff(b,B,at)
    for s,x,ts in (('l',1,(.30,)),('r',-1,(.24,.36))):
        H=np.array([x*.118,1.2,0]); d=np.array([x*np.sin(body.LEG_SPREAD),-np.cos(body.LEG_SPREAD),0]); leg=su.V[(su.V[:,0]*x>0.004)&(su.V[:,1]<1.14)]
        for t in ts:
          out[f'thigh_{s}{t}']=bindf(band(leg,H+d*t,-d+np.array([0,0,.12]),[0,0,1],.027,.005,rows=5,count=96,lift=.003,soft=3),B)
          if t==.24: continue
          at,ax=on_surface(out[f'thigh_{s}{t}'],H+d*t,[x*.45,0,1]); out[f'tbuckle_{s}{t}']=stiff(ring_shape(.0165,.003,at+ax[:,2]*.003,ax,(1,1.1),'gold',n=28,k=8,square=True),B)
    H=np.array([-.118,1.2,0]); d=np.array([-np.sin(body.LEG_SPREAD),-np.cos(body.LEG_SPREAD),0]); at,ax=on_surface(su,H+d*.245,[-1,0,.12]); a,b=pouch(at+ax[:,1]*.02+ax[:,2]*.004,ax,(.088,.155,.036)); out['tpouch']=stiff(a,B,at); out['tpbutton']=stiff(b,B,at)
    # Boots.
    for s,x in (('l',1),('r',-1)):
        bt,ax_=cached('p_boot'+s,(S,x,4),lambda: boot(B,J,x,.56,cell=.0048,foot_wide=.86,fat=.010,heel=.058,length=.90,pointed=.42)); H,d,sd=ax_; T=(bt.V-H)@d; so=bt.a['k'][:,0]==kind('sole'); W=np.zeros((len(bt.V),len(NAMES))); k=np.clip((T-1.03)/.10,0,1); W[:,NAMES.index('foot_'+s)]=k; W[:,NAMES.index('calf_'+s)]=1-k; W[so]=0; W[so,NAMES.index('foot_'+s)]=1; bt.a['w']=W; out['boot_'+s]=bt; pts=bt.V[~so]
        def shin(m,f=0): m.a['w']=np.zeros((len(m.V),len(NAMES))); m.a['w'][:,NAMES.index('calf_'+s)]=1-f; m.a['w'][:,NAMES.index('foot_'+s)]=f; return m
        out['bcuff_'+s]=shin(band(pts,H+d*.588,-d+np.array([0,0,-.10]),[0,0,1],.058,.008,rows=8,count=96,lift=.003,flare=.010))
        for q in (.70,.785,.87): out[f'bstrap_{s}{q}']=shin(band(pts,H+d*q,-d,[0,0,1],.022,.0045,rows=5,count=96,lift=.002)); at,ax=on_surface(out[f'bstrap_{s}{q}'],H+d*q+[0,0,-.03],[x*.55,0,1]); out[f'bbuckle_{s}{q}']=shin(ring_shape(.0145,.0028,at+ax[:,2]*.002,ax,(1,1.05),'gold',n=28,k=8,square=True))
        out['bankle_'+s]=shin(band(pts,H+d*1.03,-d+np.array([0,0,.25]),[0,0,1],.024,.0045,rows=5,count=96,lift=.002),.6)
    # Gloves, smooth, from the quads of the hand.
    Qh=J['Q'][(np.ravel(B.a['hand'])[J['Q']]>.30).all(1)]; us=np.unique(Qh); mm=-np.ones(len(B.V),int); mm[us]=np.arange(len(us)); N=B.normals()[us]; v3,f3,a3=st.subsurf(B.V[us]+N*.0030,mm[Qh],2,dict(w=B.a['w'][us])); g=Mesh(v3,np.concatenate([f3[:,[0,1,2]],f3[:,[0,2,3]]]),w=a3['w']); out['glove']=g
    for s in 'lr':
        SH,_,W=J[s][:3]; d=(W-SH)/np.linalg.norm(W-SH); c=0 if s=='l' else 1; out['gcuff_'+s]=bindf(band(Q.V[Q.a['arm'][:,c]>.5],SH+d*(L-.004),-d,[0,0,1],.050,.005,rows=6,count=80,lift=.004,flare=.006),B)
    return out,B,J,V
# ---- The pose ----
PARENT={k:b.get('parent') for k,b in body.RIG.items()}
def poser(J,turns,shift=(0,0,0)):
    M,R=J['M'],J['R']; G={}
    def go(b):
        if b in G: return G[b]
        p=PARENT.get(b); A,t=go(p) if p in M else (np.eye(3),np.asarray(shift,float)); h=M[b][0]@R[b][0]+M[b][1]
        if b in turns: q=np.eye(3)
        for ax,a in turns.get(b,()): q=body.rot(ax,a)@q if b in turns else q
        if b in turns: A2=A@q; G[b]=(A2,A@h+t-A2@h)
        else: G[b]=(A,t)
        return G[b]
    for b in NAMES: go(b)
    def move(V,W):
        o=np.zeros_like(V)
        for j,b in enumerate(NAMES):
            w=W[:,j:j+1]
            if w.any(): A,t=G[b]; o+=w*(V@A.T+t)
        return o/np.maximum(W.sum(1,keepdims=True),1e-9)
    return move,G
X_,Y_,Z_=[1,0,0],[0,1,0],[0,0,1]
POSE=dict(pelvis=[(Z_,.105),(Y_,-.24)], spine_01=[(Z_,-.060),(X_,-.04)], spine_02=[(Z_,-.095),(Y_,.10)], spine_03=[(Z_,-.060),(Y_,.10),(X_,-.06)], neck_01=[(Z_,.07),(Y_,.07)], head=[(Z_,.085),(Y_,.10),(X_,.045)], clavicle_l=[(Z_,-.05)], clavicle_r=[(Z_,.05)])
ARMS=dict(r=dict(wrist=(-.268,1.457,-.035),pole=(-1,.05,-.42),fingers=(.30,-.42,.86),palm=(1,-.05,-.25)),l=dict(wrist=(.380,1.235,.055),pole=(.55,0,-.85),fingers=(-.10,-.95,.28),palm=(-1,.05,-.28)))
LEGS=dict(r=dict(ankle=(-.070,.109,-.05),pole=(-.10,0,1),yaw=-.16),l=dict(ankle=(.285,.109,.17),pole=(.45,0,1),yaw=.52))
unit=lambda v: np.asarray(v,float)/np.linalg.norm(v)
def frame_(y,z): y=unit(y); z=np.asarray(z,float)-y*np.dot(z,y); z=unit(z); return np.stack([np.cross(y,z),y,z],1)
def two_bones(a,c,u,l,pole):
    v=c-a; d=min(np.linalg.norm(v),u+l-.002); v=unit(v); k=(u*u+d*d-l*l)/(2*d); p=np.asarray(pole,float); p=unit(p-v*np.dot(p,v)); return a+v*k+p*np.sqrt(max(0,u*u-k*k)),a+v*d
LEG=.618
def full_pose(J,shift=(0,2*(LEG-.55)-.020,0)):
    move,G=poser(J,POSE,shift); M,R=J['M'],J['R']; at=lambda b: M[b][0]@R[b][0]+M[b][1]; put=lambda b,A,p: G.__setitem__(b,(A,p-A@at(b)))
    for s,x in (('l',1),('r',-1)):
        q=ARMS[s]; S0,E0,W0,u,l=J[s]; A,t=G['upperarm_'+s]; sh=A@at('upperarm_'+s)+t; el,wr=two_bones(sh,np.array(q['wrist'],float),u,l,q['pole']); d=unit(W0-S0); F0=frame_(d,[0,0,1]); du,df=unit(el-sh),unit(wr-el)
        put('upperarm_'+s,frame_(du,df)@F0.T,sh); f=unit(q['fingers']); p=np.asarray(q['palm'],float); p=unit(p-f*np.dot(p,f)); th=np.cross(f,p) if s=='r' else np.cross(p,f); low=frame_(df,-du); hand=frame_(f,th)
        # The forearm turns half of the way with the hand.
        zl=low[:,2]; zt=th-df*np.dot(th,df); zt=unit(zt) if np.linalg.norm(zt)>.1 else zl; put('lowerarm_'+s,frame_(df,unit(zl*.45+zt*.55))@F0.T,el); H=hand@F0.T; put('hand_'+s,H,wr)
        for b in NAMES:
            if b.endswith('_'+s) and b.split('_')[0] in('index','middle','ring','pinky','thumb'): G[b]=G['hand_'+s]
        q=LEGS[s]; A,t=G['thigh_'+s]; hp=A@at('thigh_'+s)+t; kn,an=two_bones(hp,np.array(q['ankle'],float),LEG,LEG,q['pole']); H0=np.array([x*.118,1.2,0]); d=np.array([x*np.sin(body.LEG_SPREAD),-np.cos(body.LEG_SPREAD),0]); F0=frame_(d,[0,0,1]); put('thigh_'+s,frame_(kn-hp,q['pole'])@np.diag([1,LEG/.55,1])@F0.T,hp); put('calf_'+s,frame_(an-kn,q['pole'])@np.diag([1,LEG/.55,1])@F0.T,kn); Y=body.rot([0,1,0],q['yaw']-x*.1); put('foot_'+s,Y,an); G['ball_'+s]=G['foot_'+s]
    A,t=G['head']; h=at('head'); G['head']=(A*.955,A@h+t-A@h*.955); return move,G
if __name__=='__main__':
    o,B,J,V=build(); print(sum(len(m.V) for m in o.values()))
    move,G=full_pose(J); st.reset((800,1200),16)
    C=dict(suit=(.42,.05,.06),jacket=(.86,.80,.68),zip_=(.4,.25,.15),hem=(.3,.16,.10),cuff=(.3,.16,.1),collar=(.55,.40,.28),strap_=(.2,.1,.07),cross=(.2,.1,.07),waist=(.2,.1,.07),belt=(.2,.1,.07),pouch=(.25,.13,.09),thigh=(.2,.1,.07),tpouch=(.25,.13,.09),boot=(.18,.09,.06),bcuff=(.8,.72,.6),bstrap=(.3,.16,.1),bankle=(.3,.16,.1),glove=(.2,.1,.07),gcuff=(.2,.1,.07))
    low=1e9
    for n,m in o.items():
        m.a['rest']=m.V.copy(); v=move(m.V,m.a['w']); low=min(low,v[:,1].min()); g='buckle' in n or 'button' in n; c=(.85,.62,.3) if g else next((C[k] for k in C if n.startswith(k)),(.5,.5,.5)); st.add_mesh(n,v,m.F,st.material(n,c,.35 if g else .5,1 if g else 0))
    vis=((B.V[:,1]>1.95)&(np.abs(B.V[:,0])<.13)); st.add_mesh('skin',move(B.V,B.a['w']),B.F[vis[B.F].all(1)],st.material('skin',(.8,.6,.5)))
    print('lowest',low); y=1.2; st.light((1.6,2.9,2.8),(0,y,0),1.6,150,(1,.95,.9)); st.light((-2.2,1.6,2.2),(0,y,0),2.2,45,(.8,.9,1)); st.light((-1.8,2.2,-1.8),(0,y,0),(.7,2.4),170,(.6,.8,1)); st.light((1.9,2.0,-1.7),(0,y,0),(.7,2.4),130,(1,.72,.5))
    from PIL import Image; O='/home/claude/hero/out/'; ims=[]
    for k,(e,t) in enumerate((((0,1.35,7.2),(0,1.19,0)),((5.0,1.5,5.0),(0,1.19,0)),((-4.5,1.6,-5.4),(0,1.19,0)))): st.camera(e,t,85); st.shoot(O+f'pb{k}.png'); ims.append(Image.open(O+f'pb{k}.png').convert('RGB'))
    im=Image.new('RGB',(2400,1200)); [im.paste(x,(i*800,0)) for i,x in enumerate(ims)]; im.save(O+'pb.png')
