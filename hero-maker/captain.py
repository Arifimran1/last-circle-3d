"""River Captain: long navy coat, red waistcoat, gamcha around the neck, tall boots."""
import numpy as np, body
from parts import *
S=body.MAN
def torso_points(m,limit=.3,lo=0,hi=9): a=m.a['arm'].sum(1); return m.V[(a<limit)&(m.V[:,1]>lo)&(m.V[:,1]<hi)]
def wave(P,seed=0,f=1): return np.sin(P[:,1]*31*f+np.sin(P[:,0]*17*f+seed)*2)*.5+np.sin(P[:,0]*23*f-P[:,1]*13*f+P[:,2]*19*f+seed)*.5
def build():
    B,J,V=skin(S); fine=divide(B,1); Q=divide(Mesh(B.V,B.F,arm=B.a['arm']),2); P=fine.V; arm=fine.a['arm']; out={}; tl=along(P,J,'l')[0]; tr=along(P,J,'r')[0]; on_l=arm[:,0]>.5; on_r=arm[:,1]>.5; L=J['l'][3]+J['l'][4]; X=np.abs(P[:,0])
    def sleeve_to(t): return np.minimum(np.where(on_l,t-tl,1),np.where(on_r,t-tr,1))
    # Shirt.
    def shirt():
        f=np.minimum.reduce([P[:,1]-1.2,sleeve_to(L-.02),np.where(X<.17,2.02-.28*np.maximum(0,P[:,2]-.02)-P[:,1],1)]); m=cut(fine,f); m.V=m.V+m.normals()*.012; m=m.smooth(6); m.V=push_out(m.V,B,.009); b=m.border(); pin=np.where(b,1.,0.); return drape(m,B,pin,frames=24,grow=.05,stiff=12,bend=.2,thick=.005)
    sh=cached('c_shirt',(S,3),shirt); v=sh.V
    sh=cut(sh,np.minimum.reduce([.19-np.abs(v[:,0]),v[:,2]+.06+np.maximum(0,v[:,1]-1.9)*3,v[:,1]-1.45])); sh.a['k']=np.full((len(sh.V),1),kind('shirt')); sh.a['p']=sh.V[:,:2].copy(); out['shirt']=sh
    nk=np.array([0,2.0,-.03]); neck_pts=Q.V[(Q.V[:,1]>1.9)&(np.abs(Q.V[:,0])<.13)]
    col=band(neck_pts,[0,2.055,.0],[0,1,.42],[1,0,0],.07,.006,rows=6,lift=.008,flare=.004,kindname='shirt',arc=(np.pi*1.5+.16,np.pi*3.5-.16)); out['shirt_collar']=bind(col,B)
    # Waistcoat.
    f=np.minimum.reduce([P[:,1]-1.13-.3*np.maximum(0,X-.05)*0+0,.30-arm.sum(1),P[:,2]+.03,np.where(P[:,2]>0,(1.62+X*2.6)-P[:,1],1),1.93-P[:,1]]); w=cut(fine,f); w.V=w.V+w.normals()*.022; w=w.smooth(25,.5,hold=None); w.V=push_out(w.V,B,.02); w.a['k']=np.full((len(w.V),1),kind('waistcoat')); w.a['p']=w.V[:,:2].copy(); w.V+=w.normals()*(wave(w.V,2,1.3)*.0018)[:,None]; out['waistcoat']=w
    # Trousers.
    def trousers():
        f=np.minimum.reduce([1.27-P[:,1],P[:,1]-.44,1-2*arm.sum(1)]); m=cut(fine,f); m.V=m.V+m.normals()*.016; m=m.smooth(15); m.V=push_out(m.V,B,.013); pin=np.where(m.border(),1.,0.); return drape(m,B,pin,frames=26,grow=.07,stiff=12,bend=.3,thick=.006)
    tr_=cached('c_trousers',(S,3),trousers); tr_.a['k']=np.full((len(tr_.V),1),kind('trousers')); tr_.a['p']=np.stack([np.arctan2(tr_.V[:,2],np.abs(tr_.V[:,0])-.18)*.12,tr_.V[:,1]],1); out['trousers']=tr_; solid=join(Mesh(B.V,B.F,w=B.a['w']),Mesh(tr_.V,tr_.F,w=tr_.a['w']))
    # Coat: body and sleeves.
    opening=lambda y: np.interp(y,[1.24,1.35,1.55,1.75,1.9,2.02],[.115,.105,.10,.105,.095,.09])
    def coat():
        front=P[:,2]>.0; f=np.minimum.reduce([P[:,1]-1.245,sleeve_to(L-.035),np.where(front,X-opening(P[:,1]),1),np.where(X<.17,2.005-.2*np.maximum(0,P[:,2])-P[:,1],1)]); m=cut(fine,f); a=m.a['arm'].sum(1); m.V=m.V+m.normals()*(.04-.008*np.clip(a,0,1))[:,None]; m=m.smooth(22,.5); m.V=push_out(m.V,B,.03); b=m.border(); y=m.V[:,1]; ax=np.abs(m.V[:,0]); pin=np.zeros(len(m.V)); pin[b]=1; top=(ax<.26)&(y>1.93); pin[top]=.6; sol=join(Mesh(B.V,B.F),Mesh(w.V,w.F),Mesh(sh.V,sh.F)); q=push_out(m.V,Mesh(w.V,w.F),.016); near=(m.V[:,2]>.05)&(np.abs(m.V[:,0])<.26); m.V[near]=q[near]; m=m.smooth(4,.5); return drape(m,sol,pin,frames=34,grow=.05,stiff=18,bend=1.0,mass=.4,thick=.010)
    ct=cached('c_coat',(S,8),coat); body_part=ct.a['arm'].sum(1)<.5; p=np.stack([np.arctan2(ct.V[:,0],ct.V[:,2])*.24,ct.V[:,1]],1); ta=np.where(ct.a['arm'][:,0]>.5,along(ct.V,J,'l')[0],along(ct.V,J,'r')[0]); p[~body_part]=np.stack([ct.V[:,2],ta],1)[~body_part]; ct.a['p']=p; ct.a['k']=np.full((len(ct.V),1),kind('coat')); out['coat']=ct
    # Lapels and the edge of the front.
    wide=lambda y: np.interp(y,[1.24,1.40,1.46,1.77,1.785,1.84,1.98],[.03,.03,.045,.125,.085,.10,.085]); front=join(Mesh(ct.V,ct.F),Mesh(w.V,w.F),Mesh(sh.V,sh.F)); ys=np.concatenate([np.linspace(1.245,1.77,30),[1.776,1.785],np.linspace(1.80,1.985,10)])
    for x in (1,-1): out['lapel'+('l' if x>0 else 'r')]=bind(facing(front,lambda y:x*(opening(y)-.006),lambda y:x*(opening(y)+wide(y)),ys,9,lift=.003,thick=.007,rounds=8,curl=.006),B)
    # Collar at the back of the neck.
    cp=np.concatenate([neck_pts,ct.V[(np.abs(ct.V[:,0])<.14)&(ct.V[:,1]>1.97)]]); c2=band(cp,[0,2.03,-.02],[0,1,.30],[1,0,0],.085,.012,rows=8,lift=.006,flare=.022,kindname='lapel',arc=(np.pi-.35,2*np.pi+.35),soft=6); c2.a['edge']=(.042-c2.a['p'][:,1:2]); out['collar']=bind(c2,B)
    # Cuffs.
    for s in 'lr':
        SH,_,W=J[s][:3]; d=(W-SH)/np.linalg.norm(W-SH); pts=ct.V[(ct.a['arm'][:,0 if s=='l' else 1]>.5)]; c=band(pts,SH+d*(L-.125),-d,[0,0,1],.15,.012,rows=8,lift=.006,flare=.02,kindname='cuff'); out['cuff_'+s]=bind(c,B,only=[body.BONES.index('hand_'+s)])
        c=band(Q.V[Q.a['arm'][:,0 if s=='l' else 1]>.5],SH+d*(L-.035),-d,[0,0,1],.07,.006,rows=6,lift=.008,flare=-.002,kindname='shirt'); out['wrist_'+s]=bind(c,B,only=[body.BONES.index('hand_'+s)])
    # Tails.
    hem=ct.V[(ct.a['arm'].sum(1)<.3)&(ct.V[:,1]<1.32)]; cc,r,D,_=outline(hem,np.array([0,1.275,0.]),[0,1,0],[0,0,1],.02,96,4)
    def ring(a): i=(a%(2*np.pi))/(2*np.pi)*96; rr=np.interp(i,np.arange(97),np.append(r,r[0]))-.004; return np.array([cc[1]+np.sin(a)*rr,1.275,cc[0]+np.cos(a)*rr])
    boots=[]; 
    for s,x in (('l',1),('r',-1)):
        bt,ax_=cached('c_boot'+s,(S,x,8),lambda: boot(B,J,x,.66,foot_wide=1.06,fat=.018,cuff=.0,heel=.036)); boots.append((s,x,bt,ax_)); pts=bt.V[bt.a['k'][:,0]!=kind('sole')]; cf=band(pts,ax_[0]+ax_[1]*.712,-ax_[1],[0,0,1],.11,.010,rows=7,lift=.006,flare=.022,kindname='bootcuff'); cf.a['w']=np.zeros((len(cf.V),15)); cf.a['w'][:,body.BONES.index('shin_'+s)]=1; out['bootcuff_'+s]=cf
    def tail(a0,a1,seed):
        def make():
            m=panel(ring,a0,a1,.50,72,50,.15,ripple=.03,waves=7); m=divide(m,0); pin=np.clip(1-m.a['t'][:,0]*14,0,1); sol=join(solid,*[Mesh(b.V,b.F,w=np.zeros((len(b.V),15))) for _,_,b,_ in boots],*[Mesh(out['bootcuff_'+q].V,out['bootcuff_'+q].F,w=np.zeros((len(out['bootcuff_'+q].V),15))) for q in 'lr']); return drape(m,sol,pin,frames=50,grow=.02,stiff=14,bend=.8,mass=.4,thick=.012,air=1)
        return make
    for n,a0,a1 in (('l',.42,np.pi+.10),('r',-np.pi+.02,-.42)):
        t=cached('c_tail'+n,(S,a0,a1,10),tail(a0,a1,0)); t.a['side']=np.minimum(t.a['ang'][:,0]-a0,a1-t.a['ang'][:,0])[:,None]*.25; t.a['k'][:]=kind('tail'); 
        if n=='r': t.V=t.V+np.array([0,0,0.0])
        out['tail_'+n]=thicken(t,.007)
    hb=band(np.concatenate([hem,ct.V[(ct.a['arm'].sum(1)<.3)&(ct.V[:,1]<1.36)]]),[0,1.285,0],[0,1,0],[0,0,1],.06,.008,rows=5,lift=.006,kindname='cuff',arc=(1.25,2*np.pi-1.25),soft=6); out['halfbelt']=bind(hb,B)
    # Belt, buckle, strap across the chest.
    wp=w.V[(w.V[:,1]<1.45)]; full=np.concatenate([wp,Q.V[(Q.V[:,1]>1.1)&(Q.V[:,1]<1.45)&(np.abs(Q.V[:,0])<.3)]]); bl=band(full,[0,1.265,0],[0,1,0],[0,0,1],.07,.011,rows=6,kindname='leather',arc=(2*np.pi-.95,2*np.pi+.95)); out['belt']=bind(bl,B)
    at,axs=on_surface(out['belt'],[0,1.265,0],[0,0,1]); out['buckle']=rigid(join(ring_shape(.036,.0062,at+axs[:,2]*.004,axs,(1.15,1),'gold',square=True),box([.012,.05,.008],at+axs[:,2]*.006,axs,kindname='gold')),B)
    tp=torso_points(ct,.35,1.24,2.1); n=np.array([.66,.46,-.0]); o=np.array([-.02,1.62,0.0]); st=band(tp,o,n,[0,0,1],.055,.008,rows=5,count=110,lift=.005,kindname='strap',slab=.02,soft=5); out['strap']=bind(st,B)
    at,axs=on_surface(out['strap'],[0.03,1.60,0.05],[.05,0,1]); c,s_=np.cos(-.95),np.sin(-.95); axs=axs@np.array([[c,-s_,0],[s_,c,0],[0,0,1]]); out['strap_buckle']=rigid(ring_shape(.033,.0055,at+axs[:,2]*.004,axs,(1,1.05),'gold',square=True),B)
    # A pouch and a small bag at the belt side.
    at,axs=on_surface(ct,[0,1.33,-.02],[1,0,.15]); pc=join(box([.10,.12,.05],at+axs[:,2]*.028-axs[:,1]*.06,axs,.35,'leather',7),box([.108,.055,.056],at+axs[:,2]*.029-axs[:,1]*.022,axs,.4,'strap',7),dome(.009,at+axs[:,2]*.058-axs[:,1]*.04,axs,.6,'gold')); out['pouch']=rigid(pc,B)
    # Buttons.
    bs=[]
    for y in np.linspace(1.35,1.585,5): at,axs=on_surface(w,[0,y,0],[0,0,1]); bs.append(dome(.0095,at,axs,.55,'gold'))
    for s in (1,-1):
        for y in (1.33,1.43,1.53): at,axs=on_surface(ct,[s*.165,y,0],[s*.1,0,1]); bs.append(dome(.0145,at,axs,.5,'gold'))
        for z in (-.02,.03): 
            SH,_,W=J['l' if s>0 else 'r'][:3]; d=(W-SH)/np.linalg.norm(W-SH); at,axs=on_surface(out['cuff_l' if s>0 else 'cuff_r'],SH+d*(L-.09+z*1.2),[s*.7,.6,.5]); bs.append(dome(.0115,at,axs,.5,'gold'))
    bt=join(*bs); out['buttons']=bind(bt,B)
    # Gamcha: two turns around the neck, with two hanging ends.
    base=np.concatenate([out['collar'].V,out['shirt_collar'].V]); tubes=[]
    for k,(yy,lean,rad,add) in enumerate(((1.985,.52,.034,.018),(2.02,.36,.030,.026))):
        c,r0,D,(n_,u_,v_)=outline(np.concatenate([base,Q.V[(np.abs(Q.V[:,0])<.16)&(Q.V[:,1]>1.85)&(Q.V[:,1]<2.12)]]),np.array([0,yy,0.02]),[0,1,lean],[1,0,0],.03,48,6); rr=r0+add; rr=rr+.006*np.sin(np.arange(48)*.9+k); X_=c+D*rr[:,None]; ln=np.array([0,yy,.02])+X_[:,:1]*u_+X_[:,1:]*v_; ln=np.concatenate([ln,ln[:3]]); fold=lambda L_,a: 1+.16*np.sin(a*5+L_*9)+.09*np.sin(a*9-L_*14+1); tubes.append(tubeline(ln,rad,18,'gamcha',flat=1.15,fold=fold))
    knot=np.array([.055,1.90,.0]); hit,_=on_surface(join(Mesh(w.V,w.F,w=w.a['w']),Mesh(ct.V,ct.F,w=ct.a['w']),Mesh(sh.V,sh.F,w=sh.a['w'])),[.055,1.88,0],[.1,0,1]); kn=np.array([.045,1.885,hit[2]+.05]); tubes.append(tubeline([kn+[-.045,.03,-.012],kn+[-.02,.012,.006],kn+[.01,-.002,.008],kn+[.035,-.022,-.008]],[.026,.036,.036,.026],14,'gamcha',fold=lambda L_,a:1+.12*np.sin(a*5+L_*30)))
    g=join(*tubes); out['gamcha']=bind(g,B)
    sol=join(*[Mesh(q.V,q.F,w=np.zeros((len(q.V),1))) for q in (B,ct,w,out['lapell'],out['lapelr'],out['belt'],out['strap'])])
    def ends():
        r=[]
        for dx,dz,ln,ang in ((-.03,.03,.40,-.22),(.03,.05,.33,.10)):
            cols,rows=16,40; u=np.linspace(-.5,.5,cols); P_=[];PP=[]
            for i in range(rows):
                t=i/(rows-1); wd=.045+.075*min(1,t*2.2); gather=.007*np.sin(u*11)*(1-min(1,t*1.6)); P_.append(np.stack([kn[0]+dx+u*wd+np.sin(ang)*ln*t,np.full(cols,kn[1]-.01-ln*t*np.cos(ang)),kn[2]+.012+dz+gather+.03*t],1)); PP.append(np.stack([u*.16,np.full(cols,ln*t)],1))
            m=grid(np.array(P_),False,p=np.array(PP),t=np.repeat(np.linspace(0,1,rows),cols)[:,None]); m.a['k']=np.full((len(m.V),1),kind('gamcha')); m.a['end']=np.full((len(m.V),1),len(r)*1.); r.append(m)
        m=join(*r); return drape(m,sol,np.clip(1-m.a['t'][:,0]*12,0,1),frames=46,stiff=10,bend=.3,mass=.2,thick=.008,air=2)
    e=cached('c_ends',(S,kn.round(3).tolist(),9),ends); N=e.normals(); e=e if (N[:,2]).mean()>0 else flip(e); e=thicken(e,.005); out['ends']=bind(e,B)
    # Boots.
    for s,x,bt,(H,d,sd) in boots:
        T=(bt.V-H)@d; W=np.zeros((len(bt.V),15)); k=np.clip((T-1.02)/.10,0,1); W[:,body.BONES.index('foot_'+s)]=k; W[:,body.BONES.index('shin_'+s)]=1-k; so=bt.a['k'][:,0]==kind('sole'); W[so]=0; W[so,body.BONES.index('foot_'+s)]=1; bt.a['w']=W; out['boot_'+s]=bt
        pts=bt.V[(~so)]
        for q in (.93,1.03):
            b2=band(pts,H+d*q,-d*1.0+np.array([0,0,.25 if q>1 else 0]),[0,0,1],.03,.006,rows=4,lift=.003,kindname='strap'); W=np.zeros((len(b2.V),15)); k=1. if q>1 else 0.; W[:,body.BONES.index('foot_'+s)]=k*.6; W[:,body.BONES.index('shin_'+s)]=1-k*.6; b2.a['w']=W; out[f'bootstrap_{s}{q}']=b2
    return out,B,J,fine
if __name__=='__main__':
    import view
    o,B,J,fine=build(); print({k:len(m.F) for k,m in o.items()}); print(sum(len(m.F) for m in o.values()))
    view.scene((1000,1100),24); C=dict(shirt=(.8,.76,.66),waistcoat=(.3,.03,.04),trousers=(.16,.13,.11),coat=(.03,.05,.12),lapel=(.05,.07,.15),cuff=(.05,.07,.15),tail=(.03,.05,.12),leather=(.17,.08,.04),strap=(.2,.1,.05),gold=(.8,.55,.2),gamcha=(.6,.08,.07),boot=(.1,.05,.03),bootcuff=(.2,.1,.06),sole=(.03,.03,.03),metal=(.5,.5,.5))
    for n,m in o.items():
        ks=np.unique(m.a['k'].round()).astype(int)
        for q in ks: sub=m.keep((m.a['k'][m.F][:,:,0].mean(1).round()==q)); view.mesh(n,sub.V,sub.F,C.get(KINDS[q],(.5,.5,.5)),.35 if KINDS[q] in('leather','strap','boot','bootcuff','gold') else .8)
    vis=(B.V[:,1]>1.98)|(B.a['hand']>.3); f=B.F[vis[B.F].all(1)]; view.mesh('skin',B.V,f,(.42,.25,.16),.45)
    import sys
    for i,(e,t,l) in enumerate([((.9,1.6,4.3),(0,1.22,0),50),((-1.4,1.7,-4.1),(0,1.22,0),50),((.45,1.9,2.0),(0,1.72,0),50)]): view.shoot(f'/home/claude/hero/out/c{i}.png',e,t,l)
    from PIL import Image
    a=[Image.open(f'/home/claude/hero/out/c{c}.png').convert('RGB') for c in range(3)]; im=Image.new('RGB',(1950,715)); [im.paste(x.resize((650,715)),(i*650,0)) for i,x in enumerate(a)]; im.save('/home/claude/hero/out/c.png')
