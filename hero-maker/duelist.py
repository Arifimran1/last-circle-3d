"""Jamdani Duelist: teal wrap tunic with woven motifs and a gold edge, ivory sleeves, red sash, leather corset, one steel shoulder."""
import numpy as np, body
from parts import *
S=body.WOMAN
def build():
    B,J,V=skin(S); fine=divide(B,1); Q=divide(Mesh(B.V,B.F,arm=B.a['arm']),2); P=fine.V; arm=fine.a['arm']; out={}; tl=along(P,J,'l')[0]; tr=along(P,J,'r')[0]; on_l=arm[:,0]>.5; on_r=arm[:,1]>.5; L=J['l'][3]+J['l'][4]; X=np.abs(P[:,0]); BI=body.BONES.index
    def sleeve_to(t): return np.minimum(np.where(on_l,t-tl,1),np.where(on_r,t-tr,1))
    # Ivory shirt: only the sleeves and the collar are seen.
    def shirt():
        f=np.minimum.reduce([P[:,1]-1.35,sleeve_to(L-.168),np.where(X<.15,2.0-.25*np.maximum(0,P[:,2]-.0)-P[:,1],1)]); m=cut(fine,f); a=np.clip(m.a['arm'].sum(1),0,1); m.V=m.V+m.normals()*(.010+.016*a)[:,None]; m=m.smooth(10); m.V=push_out(m.V,B,.009); pin=np.where(m.border(),1.,0.); pin[m.a['arm'].sum(1)<.2]=1; return drape(m,B,pin,frames=34,grow=.11,stiff=9,bend=.15,mass=.2,thick=.006)
    sh=cached('d_shirt',(S,7),shirt); ta=np.where(sh.a['arm'][:,0]>.5,along(sh.V,J,'l')[0],along(sh.V,J,'r')[0]); SL,_,WL=J['l'][:3]; sh.a['p']=np.stack([np.arctan2(sh.V[:,2]-SL[2],sh.V[:,1]-np.interp(np.abs(sh.V[:,0]),[SL[0],WL[0]],[SL[1],WL[1]]))*.07,ta],1); sh.a['k']=np.full((len(sh.V),1),kind('ivory')); sh=cut(sh,sh.a['arm'].sum(1)-.12); out['shirt']=sh
    neck_pts=Q.V[(Q.V[:,1]>1.85)&(np.abs(Q.V[:,0])<.11)]
    # Tunic top: no sleeves, closed with a line from the neck to the waist.
    def top():
        f=np.minimum.reduce([P[:,1]-1.24,soften(fine,.50-arm.sum(1),34)*.3,np.where(X<.15,2.0-.38*np.maximum(0,P[:,2]+.0)-P[:,1],1)]); m=cut(fine,f); m.V=m.V+m.normals()*.021; m=m.smooth(16); m.V=push_out(m.V,B,.018); b=m.border(); return drape(m,join(Mesh(B.V,B.F),Mesh(sh.V,sh.F)),np.where(b,1.,0.),frames=22,grow=.025,stiff=15,bend=.5,thick=.007)
    tp=cached('d_top',(S,9),top); tp.a['p']=np.stack([np.arctan2(tp.V[:,0],tp.V[:,2])*.2,tp.V[:,1]],1); tp.a['k']=np.full((len(tp.V),1),kind('teal')); out['top']=tp
    col=band(neck_pts,[0,2.022,-.02],[0,1,.38],[1,0,0],.105,.007,rows=7,lift=.010,flare=.006,kindname='collar',arc=(np.pi*1.5+.10,np.pi*3.5-.10)); out['collar']=bind(col,B)
    # Armhole edge.
    # Leggings.
    def leg():
        f=np.minimum.reduce([1.27-P[:,1],P[:,1]-.50,1-2*arm.sum(1)]); m=cut(fine,f); m.V=m.V+m.normals()*.009; m=m.smooth(8); m.V=push_out(m.V,B,.007); return drape(m,B,np.where(m.border(),1.,0.),frames=22,grow=.03,stiff=14,bend=.2,thick=.004)
    lg=cached('d_leg',(S,3),leg); lg.a['k']=np.full((len(lg.V),1),kind('leggings')); lg.a['p']=np.stack([np.arctan2(lg.V[:,2],np.abs(lg.V[:,0])-.18)*.1,lg.V[:,1]],1); out['leggings']=lg
    # Boots.
    boots=[]
    for s,x in (('l',1),('r',-1)):
        bt,ax=cached('d_boot'+s,(S,x,9),lambda: boot(B,J,x,.60,foot_wide=.92,fat=.013,heel=.052,length=.93,pointed=.35)); H,d,sd=ax; T=(bt.V-H)@d; so=bt.a['k'][:,0]==kind('sole'); W=np.zeros((len(bt.V),15)); k=np.clip((T-1.02)/.10,0,1); W[:,BI('foot_'+s)]=k; W[:,BI('shin_'+s)]=1-k; W[so]=0; W[so,BI('foot_'+s)]=1; bt.a['w']=W; out['boot_'+s]=bt; boots.append(bt); pts=bt.V[~so]
        def on_shin(m,f=0): m.a['w']=np.zeros((len(m.V),15)); m.a['w'][:,BI('shin_'+s)]=1-f; m.a['w'][:,BI('foot_'+s)]=f; return m
        out['rim_'+s]=on_shin(band(pts,H+d*.617,-d,[0,0,1],.035,.007,rows=5,lift=.002,flare=.004,kindname='bootcuff'))
        for q in (.70,.80,.90): out[f'bstrap_{s}{q}']=on_shin(band(pts,H+d*q,-d,[0,0,1],.024,.005,rows=4,lift=.002,kindname='strap')); at,axs=on_surface(out[f'bstrap_{s}{q}'],H+d*q+[0,0,-.03],[x,0,.35]); out[f'bbuckle_{s}{q}']=on_shin(ring_shape(.0155,.0035,at+axs[:,2]*.002,axs,(1,1.05),'metal',n=16,k=6,square=True))
        out['ankle_'+s]=on_shin(band(pts,H+d*1.03,-d+np.array([0,0,.25]),[0,0,1],.026,.005,rows=4,lift=.002,kindname='strap'),.6)
    # Skirt: front and back panels, open at the sides.
    zero=lambda m: Mesh(m.V,m.F,w=np.zeros((len(m.V),15))); hem=tp.V[(tp.a['arm'].sum(1)<.3)&(tp.V[:,1]<1.32)]; cc,r,D,_=outline(np.concatenate([hem,Q.V[(np.abs(Q.V[:,1]-1.25)<.02)&(np.abs(Q.V[:,0])<.3)]]),np.array([0,1.265,0.]),[0,1,0],[0,0,1],.03,96,4)
    def ring(add):
        def f(a): i=(a%(2*np.pi))/(2*np.pi)*96; rr=np.interp(i,np.arange(97),np.append(r,r[0]))+add; return np.array([cc[1]+np.sin(a)*rr,1.275,cc[0]+np.cos(a)*rr])
        return f
    solid=join(zero(B),zero(lg),*[zero(b) for b in boots],zero(out['rim_l']),zero(out['rim_r'])); under=None
    for n,a0,a1,low,add,wv,point in (('back',np.pi-1.42,np.pi+1.42,.50,.004,6,.06),('front',-1.30,1.02,.60,.010,7,.10)):
        mid=(a0+a1)/2
        def make():
            m=panel(ring(add),a0,a1,low,80,50,.10,ripple=.028,waves=wv,y_end=lambda a:low-point*np.cos(min(1,abs(a-mid)/((a1-a0)/2))*np.pi/2)+point*.3); pin=np.clip(1-m.a['t'][:,0]*12,0,1); return drape(m,solid,pin,frames=52,grow=.015,stiff=12,bend=.35,mass=.25,thick=.010,air=1)
        m=cached('d_panel_'+n,(S,a0,a1,low,add,wv,point,7),make); g=m.a['p'].copy(); m.a['side']=np.minimum(m.a['ang'][:,0]-a0,a1-m.a['ang'][:,0])[:,None]*.30; m.a['low']=(1-m.a['t'])*.72; m.a['k'][:]=kind('panel'); out['panel_'+n]=thicken(m,.005)
    # Corset.
    cp=np.concatenate([tp.V[(tp.a['arm'].sum(1)<.3)&(tp.V[:,1]<1.52)],Q.V[(Q.V[:,1]>1.15)&(Q.V[:,1]<1.5)&(np.abs(Q.V[:,0])<.25)]]); cs=band(cp,[0,1.36,0],[0,1,0],[0,0,1],.17,.010,rows=14,count=96,lift=.003,kindname='corset',soft=3,slab=.02); out['corset']=bind(cs,B)
    for y in (1.30,1.36,1.42):
        at,axs=on_surface(cs,[0,y,0],[0,0,1]); out[f'cbuckle{y}']=rigid(join(ring_shape(.0185,.0036,at+axs[:,2]*.003,axs,(1.2,.9),'gold',n=20,k=6,square=True),box([.007,.026,.005],at+axs[:,2]*.004,axs,.3,'gold',4)),B)
    # Sash with a knot at the left hip.
    sp=np.concatenate([cs.V,out['panel_back'].V[out['panel_back'].V[:,1]>1.2],out['panel_front'].V[out['panel_front'].V[:,1]>1.2]]); tubes=[]
    for k,(yy,lean) in enumerate(((1.262,.10),(1.235,-.05))):
        o=np.array([0,yy,0.]); c,r0,D2,(n_,u_,v_)=outline(sp,o,[lean*.8,1,lean],[0,0,1],.02,64,6); rr=r0+.013; ln=o+(c+D2*rr[:,None])[:,:1]*u_+(c+D2*rr[:,None])[:,1:]*v_; ln=np.concatenate([ln,ln[:3]]); tubes.append(tubeline(ln,.022,14,'sash',flat=1.0,fold=lambda L_,a:1+.14*np.sin(a*4+L_*11)+.08*np.sin(a*7-L_*17)))
    kx=np.array([.9,0,.62]); kx/=np.linalg.norm(kx); at,axs=on_surface(join(*tubes),[0,1.25,0],kx); kn=at+kx*.012; tubes.append(tubeline([kn+axs[:,0]*-.035+[0,.012,0],kn+axs[:,0]*-.01+kx*.012,kn+axs[:,0]*.02+kx*.01+[0,-.01,0],kn+axs[:,0]*.035+[0,-.025,0]],[.018,.030,.030,.02],12,'sash',fold=lambda L_,a:1+.13*np.sin(a*5+L_*30))); out['sash']=bind(join(*tubes),B)
    def ends():
        rr=[]
        for sx,ln,w0,out_ in ((-.02,.50,.14,.02),(.03,.40,.12,.035)):
            cols,rows=16,44; u=np.linspace(-.5,.5,cols); P_=[];PP=[]
            for i in range(rows):
                t=i/(rows-1); wd=.03+(w0-.03)*min(1,t*2.0); q=kn+axs[:,0]*(sx+sx*t*1.5)+kx*(out_+.05*t)+np.array([0,-.02-ln*t,0]); P_.append(q+np.outer(u*wd,axs[:,0])+np.outer(.016*np.sin(u*16)*(1-min(1,t*1.4)),kx)); PP.append(np.stack([u*.2,np.full(cols,ln*t)],1))
            m=grid(np.array(P_),False,p=np.array(PP),t=np.repeat(np.linspace(0,1,rows),cols)[:,None]); m.a['k']=np.full((len(m.V),1),kind('sash')); m.a['end']=np.full((len(m.V),1),float(len(rr))); rr.append(m)
        m=join(*rr); return drape(m,join(solid,zero(out['panel_front']),zero(out['panel_back'])),np.clip(1-m.a['t'][:,0]*12,0,1),frames=50,stiff=8,bend=.1,mass=.12,thick=.008,air=2)
    e=cached('d_ends',(S,kn.round(3).tolist(),6),ends); N=e.normals(); e=e if (N@kx).mean()>0 else flip(e); out['ends']=thicken(e,.003)
    # Bracers and gloves.
    def glove():
        m=cut(fine,np.minimum(np.ravel(fine.a['hand'])-.35,1)); m.V=m.V+m.normals()*.004; return m
    gl=glove(); gl.a['k']=np.full((len(gl.V),1),kind('glove')); gl.a['p']=gl.V[:,:2].copy(); out['gloves']=gl
    for s in 'lr':
        SH,E_,W=J[s][:3]; d=(W-SH)/np.linalg.norm(W-SH); col_=0 if s=='l' else 1; pts=Q.V[Q.a['arm'][:,col_]>.5]; sgn=1 if s=='l' else -1
        out['bracer_'+s]=bind(band(pts,SH+d*(L-.105),-d,[0,0,1],.17,.009,rows=12,lift=.006,flare=.014,kindname='leather'),B,only=[BI('hand_'+s)])
        for q in (.165,.05): out[f'brband_{s}{q}']=bind(band(out['bracer_'+s].V,SH+d*(L-q),-d,[0,0,1],.022,.004,rows=4,lift=.001,kindname='strap'),B,only=[BI('hand_'+s)])
        # A steel plate on the outside.
        o=SH+d*(L-.105); ou=np.cross(d,[0,0,1]); ou=ou*np.sign(ou[0]*sgn); rows=[]
        for t in np.linspace(-1,1,14):
            row=[]
            for a in np.linspace(-1,1,13):
                hw=.95*np.sqrt(max(0,1-abs(t)**3.0))+.02; an=a*hw; dr=ou*np.cos(an)+np.array([0,0,1.])*np.sin(an); row.append((o+d*t*.072,dr))
            rows.append(row)
        bv=BVHTree.FromPolygons(out['bracer_'+s].V.tolist(),out['bracer_'+s].F.tolist()); R=np.zeros((14,13,3)); ed=np.zeros((14,13,1))
        for i,row in enumerate(rows):
            for j,(c,dr) in enumerate(row):
                h=bv.ray_cast((c+dr*.3).tolist(),(-dr).tolist()); R[i,j]=(np.array(h[0]) if h[0] is not None else c+dr*.06)+dr*.007; ed[i,j]=min(13-i,i,12-j,j)*.012
        pl=grid(R,False,p=ed.repeat(2,2),edge=ed); pl=pl if (pl.normals()@ou).mean()>0 else flip(pl); pl.a['k']=np.full((len(pl.V),1),kind('plate')); pl=thicken(pl,.005); out['plate_'+s]=bind(pl,B,only=[BI('hand_'+s)])
    # Steel shoulder on the left: four plates, one under the other.
    SH=J['l'][0]; dn=(J['l'][2]-SH)/np.linalg.norm(J['l'][2]-SH); up=np.cross([0,0,1],dn); up=up if up[1]>0 else -up
    for i in range(4):
        R=np.zeros((9,25,3)); ed=np.zeros((9,25,1)); c=SH+np.array([.012,-.012,0])+dn*(.0+i*.045); base=.118-.006*i
        for a in range(9):
            for b in range(25):
                t=a/8; an=(b/24*2-1)*(1.55-.10*i); lat=-.52+t*.62 if i==0 else 0; rad=base+.010*t+(.006 if i else 0); 
                if i==0: pos=c+dn*(-.085+.135*t)+ (up*np.cos(an)+np.array([0,0,1.])*np.sin(an))*rad*np.sin(np.clip(.55+t*1.05,0,np.pi/2))
                else: pos=c+dn*(-.012+.062*t)+(up*np.cos(an)+np.array([0,0,1.])*np.sin(an))*rad
                R[a,b]=pos; ed[a,b]=min((8-a)*.0085,(b)*.011,(24-b)*.011)
        pl=grid(R,False,p=ed.repeat(2,2),edge=ed); pl=pl if (pl.normals()@up).mean()>0 else flip(pl); pl.a['k']=np.full((len(pl.V),1),kind('plate')); pl=thicken(pl,.005); W=np.zeros((len(pl.V),15)); k=[.45,.75,.95,1][i]; W[:,BI('arm_l')]=k; W[:,BI('chest')]=1-k; pl.a['w']=W; out[f'pauldron{i}']=pl
    # Strap across the chest that holds it.
    tpv=np.concatenate([tp.V[(tp.a['arm'].sum(1)<.35)]]); n=np.array([-.62,.55,0.]); st=band(tpv,[.02,1.66,0],n,[0,0,1],.034,.006,rows=4,count=100,lift=.004,kindname='strap',slab=.02,soft=6); out['strap']=bind(st,B)
    at,axs=on_surface(st,[.02,1.68,.05],[.0,0,1]); c_,s_=np.cos(.85),np.sin(.85); axs=axs@np.array([[c_,-s_,0],[s_,c_,0],[0,0,1]]); out['strapbuckle']=rigid(ring_shape(.021,.004,at+axs[:,2]*.003,axs,(1,1.05),'gold',n=20,k=6,square=True),B)
    at,axs=on_surface(out['corset'],[0,1.31,-.02],[-1,0,.1]); out['pouch']=rigid(join(box([.085,.10,.042],at+axs[:,2]*.03-axs[:,1]*.07,axs,.35,'leather',6),box([.092,.05,.048],at+axs[:,2]*.031-axs[:,1]*.035,axs,.4,'strap',6),dome(.008,at+axs[:,2]*.056-axs[:,1]*.052,axs,.6,'gold')),B)
    return out,B,J,fine
COLORS=dict(ivory=(.75,.7,.58),teal=(.02,.13,.13),collar=(.02,.13,.13),panel=(.02,.13,.13),leggings=(.05,.03,.04),boot=(.07,.035,.025),bootcuff=(.15,.07,.04),strap=(.15,.07,.04),metal=(.5,.5,.5),corset=(.12,.055,.03),gold=(.8,.55,.2),sash=(.45,.03,.04),glove=(.07,.04,.03),leather=(.13,.06,.035),plate=(.45,.47,.5),sole=(.03,.03,.03))
def show(o,B,C,name,vis):
    import view
    from PIL import Image
    view.scene((1000,1100),20)
    for n,m in o.items():
        for q in np.unique(m.a['k'].round()).astype(int): sub=m.keep((m.a['k'][m.F][:,:,0].mean(1).round()==q)); view.mesh(n,sub.V,sub.F,C.get(KINDS[q],(.5,.5,.5)),.35 if KINDS[q] in('leather','strap','boot','bootcuff','gold','plate','metal','corset') else .8)
    f=B.F[vis[B.F].all(1)]; view.mesh('skin',B.V,f,(.42,.25,.16),.45)
    for i,(e,t,l) in enumerate([((.9,1.6,4.3),(0,1.22,0),50),((-1.4,1.7,-4.1),(0,1.22,0),50),((.45,1.75,2.0),(0,1.62,0),50)]): view.shoot(f'/home/claude/hero/out/{name}{i}.png',e,t,l)
    a=[Image.open(f'/home/claude/hero/out/{name}{c}.png').convert('RGB') for c in range(3)]; im=Image.new('RGB',(1950,715)); [im.paste(x.resize((650,715)),(i*650,0)) for i,x in enumerate(a)]; im.save(f'/home/claude/hero/out/{name}.png')
if __name__=='__main__':
    o,B,J,fine=build(); print(sum(len(m.F) for m in o.values())); show(o,B,COLORS,'d',(B.V[:,1]>1.94)&(np.abs(B.V[:,0])<.12))
