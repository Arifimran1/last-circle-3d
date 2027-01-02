"""The look of every material: colour, roughness, metal, small height, and how see-through it is."""
import numpy as np
from parts import KINDS,kind
from cloth import sample,mask
def h3(i,j,k,s=0):
    n=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+k.astype(np.int64)*2147483647+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def noise(P,f=1.,s=0):
    Q=np.asarray(P,float)*f
    if Q.shape[1]==2: Q=np.concatenate([Q,np.zeros((len(Q),1))],1)
    I=np.floor(Q); t=Q-I; t=t*t*(3-2*t); I=I.astype(np.int64); r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+h3(I[:,0]+a,I[:,1]+b,I[:,2]+c,s)*(t[:,0] if a else 1-t[:,0])*(t[:,1] if b else 1-t[:,1])*(t[:,2] if c else 1-t[:,2])
    return r
def fbm(P,f=1.,n=4,s=0): return sum(noise(P,f*2**i,s+i)*.5**i for i in range(n))/sum(.5**i for i in range(n))
def cells(P,f,s=0):
    Q=np.asarray(P,float)*f; I=np.floor(Q).astype(np.int64); best=np.full(len(Q),9.); sec=best.copy()
    for a in (-1,0,1):
        for b in (-1,0,1):
            for c in (-1,0,1): J=I+[a,b,c]; C=J+np.stack([h3(J[:,0],J[:,1],J[:,2],s+q) for q in (1,2,3)],1); d=np.linalg.norm(Q-C,axis=1); m=d<best; sec=np.where(m,best,np.minimum(sec,d)); best=np.where(m,d,best)
    return best,sec
def rgb(*c): return np.array(c,float)/255
def mix(a,b,t): t=np.asarray(t,float); t=t[:,None] if t.ndim==1 else t; return a*(1-t)+b*t
def step(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def line(x,at,w,soft=.0006): return 1-step(w/2-soft,w/2+soft,np.abs(x-at))
def weave(p,f=900): return (np.sin(p[:,0]*f)*.5+.5)*(np.sin(p[:,1]*f)*.5+.5)
def buti(p,sx,sy,unit,seed=0):
    """Small woven flowers, made of steps like on a real Jamdani loom."""
    r=np.floor(p[:,1]/sy); x=(p[:,0]+(r%2)*sx/2)/sx; cx=(x-np.floor(x)-.5)*sx; cy=(p[:,1]/sy-r-.5)*sy; i=np.round(cx/unit); j=np.round(cy/unit); a=np.abs(i); b=np.abs(j); core=(a+b<=1); ring=(a+b==4)|((a+b==3)&(a!=b)&((a==0)|(b==0))); petal=((a==b)&(a<=3)&(a>=2))|((a==0)&(b>=5)&(b<=6))|((b==0)&(a>=5)&(a<=6)); return (core|ring|petal).astype(float)
def temple(x,h,period,high,unit):
    """A row of stepped triangles."""
    u=(x/period-np.floor(x/period)-.5)*period; i=np.abs(np.round(u/unit)); j=np.floor(h/unit); n=np.floor(high/unit); full=(i<=(n-j)*period/2/unit/n)&(j>=0)&(j<n); hollow=(i<=(n-j)*period/2/unit/n-2)&(j>=1)&(j<n-2); dot=(i<=0)&(j>=1)&(j<n*.45); return ((full&~hollow)|dot).astype(float)
def leather(d,m,base,worn,rough=.48,grain=230,edge=None):
    P=d['P'][m]; a,b=cells(P,grain,5); g=np.clip((b-a)*2.2,0,1); n=fbm(P,14,4,2); w=fbm(P,42,3,9); c=mix(base[None],worn[None],np.clip((n-.48)*2.4,0,1)*.55); c=c*(1-.20*(1-g))[:,None]*(.86+.28*w)[:,None]; r=rough+.16*(1-g)+.14*(w-.5); h=g*.00032+w*.0005
    if edge is not None: e=1-step(.0015,.006,edge); c=mix(c,worn[None]*1.25,e*.55*np.clip(w*1.6-.1,0,1)); h=h-.0006*e
    return c,r,np.zeros(len(P)),h
def stitches(x,y,at,long=.011,thick=.0016): return line(y,at,thick,.0004)*(np.abs((x/long)%1-.5)<.33)
def shade(d,ctx):
    n=len(d['P']); col=np.zeros((n,3)); rough=np.full(n,.8); metal=np.zeros(n); high=np.zeros(n); alpha=np.ones(n); P=d['P']; ao=d['ao']; J=ctx['J']; C=ctx['colors']
    def put(m,c,r,me,h,a=None):
        col[m]=c; rough[m]=r; metal[m]=me; high[m]=h
        if a is not None: alpha[m]=a
    def has(k): m=d['k']==kind(k); return m if m.any() else None
    def wool(m,base,twill=True,dust=.06):
        p=d['p'][m]; q=P[m]; t=np.sin((p[:,0]+p[:,1])*1500)*.5+.5; f=fbm(q,160,3,3); big=fbm(q,7,4,1); c=base[None]*(.80+.16*t+.22*f)[:,None]*(.9+.22*big)[:,None]; c=mix(c,rgb(120,112,100)[None],dust*np.clip(big*2-.9,0,1)); return c,.93-.05*f,0,t*.00010+f*.0004
    m=has('skin')
    if m is not None: skin(d,m,ctx,put)
    m=has('eye')
    if m is not None:
        q=d['dir'][m]; q=q/np.linalg.norm(q,axis=1,keepdims=True); a=np.arccos(np.clip(q[:,2],-1,1)); ph=np.arctan2(q[:,1],q[:,0]); iris=.40; pup=.15; fib=noise(np.stack([ph*9,a*6],1),1.,4)*.6+noise(np.stack([ph*26,a*9],1),1.,8)*.4; ic=mix(C['iris'][0][None],C['iris'][1][None],np.clip((a-pup)/(iris-pup),0,1)**1.3*.4+fib*.45); ic=mix(ic,ic*.25,step(iris-.09,iris-.01,a)); ic=mix(ic,np.array([[.01,.008,.008]]),1-step(pup-.03,pup+.03,a)); white=mix(rgb(226,218,210)[None],rgb(196,140,126)[None],step(.6,1.1,a)*.7); c=mix(ic,white,step(iris-.02,iris+.03,a)); up=np.clip((q[:,1]-.05)*1.6,0,1); c=c*(1-.26*up)[:,None]; glint=np.exp(-(((q[:,0]+.13)/.045)**2+((q[:,1]-.16)/.05)**2)); c=mix(c,np.ones((1,3)),glint*.9); put(m,c,.12,0,0*a)
    m=has('ivory')
    if m is not None:
        p=d['p'][m]; q=P[m]; w=weave(p,1100); mo=buti(p,.046,.052,.0026); f=fbm(q,120,3,4); c=C['ivory'][None]*(.90+.08*w+.10*f)[:,None]; c=mix(c,C['gold_thread'][None],mo*.80); put(m,c,.84-.25*mo,0,w*.00012+mo*.0004+f*.0003)
    def teal(m,base,low=None,side=None):
        p=d['p'][m]; q=P[m]; w=weave(p,1000); f=fbm(q,120,3,4); big=fbm(q,6,4,2); c=base[None]*(.82+.10*w+.18*f)[:,None]*(.88+.24*big)[:,None]; gold=buti(p,.060,.070,.0032)*(d['N'][m][:,1]<.52); red=np.zeros(len(p))
        if low is not None:
            hem=np.minimum(low,np.where(side<.9,side*1.0,9)); gold=gold*(hem>.095); gold=np.maximum.reduce([gold,line(hem,.006,.009),line(hem,.0265,.0025),line(hem,.0745,.0025),line(hem,.084,.0035)]); along=np.where(low<=side,p[:,0],p[:,1]); gold=np.maximum(gold,temple(along,hem-.030,.036,.042,.0028)*(hem>.029)*(hem<.073)); red=line(hem,.0175,.011)+line(hem,.0795,.004)*0
        return c,gold,red,w,f
    def cloth_with_gold(m,c,gold,red,w,f): gold=np.clip(gold,0,1); red=np.clip(red,0,1)*(1-gold); c=mix(c,C['crimson'][None],red); c=mix(c,C['gold_thread'][None]*(.85+.3*f)[:,None],gold); put(m,c,.80-.32*gold-.05*red,.25*gold,w*.00012+gold*.0005+f*.0003)
    m=has('panel')
    if m is not None: c,g,r,w,f=teal(m,C['teal'],d['low'][m][:,0],d['side'][m][:,0]); cloth_with_gold(m,c,g,r,w,f)
    m=has('teal')
    if m is not None:
        c,g,r,w,f=teal(m,C['teal']); q=P[m]; ln=(q[:,0]-(-.085+(1.985-q[:,1])*.36))*.94; front=q[:,2]>.0; on=front&(q[:,1]<1.99); e=np.where(on,ln,9); g=np.where(np.abs(e)<.03,0,g); g=np.maximum.reduce([g,line(e,.020,.003),line(e,-.020,.003),temple(q[:,1],e+.012,.026,.022,.0026)*(np.abs(e)<.016)]); r=(np.abs(e)<.018)*1.; ah=ctx['arm_edge'](q); g=np.maximum(g,line(ah,.010,.008)); cloth_with_gold(m,c,g,r,w,f); high[m]=high[m]-.0016*line(e,-.0235,.003)
    m=has('collar')
    if m is not None:
        c,g,r,w,f=teal(m,C['teal']); y=d['p'][m][:,1]; g=np.maximum.reduce([line(y,.046,.007),line(y,.030,.0025),temple(d['p'][m][:,0],y-.002,.024,.022,.0026)*(y>.002)*(y<.026),line(y,-.004,.0025)]); cloth_with_gold(m,c,g,0*g,w,f)
    for name,key in (('sash','crimson'),('ribbon','crimson')):
        m=has(name)
        if m is not None:
            p=d['p'][m]; q=P[m]; w=weave(p,1000); f=fbm(q,90,3,4); L=p[:,1]; c=C[key][None]*(.78+.14*w+.26*f)[:,None]; g=np.zeros(len(q))
            if name=='sash' and 'end' in d: e=d['end'][m][:,0]; tip=np.where(d['t'][m][:,0]>0,(1-d['t'][m][:,0])*np.where(e<.5,.5,.4),9); g=np.maximum.reduce([line(tip,.010,.012),line(tip,.030,.004),temple(p[:,0],tip-.036,.024,.03,.0026)*(tip>.035)*(tip<.066),line(tip,.074,.004)])
            c=mix(c,C['gold_thread'][None],g); put(m,c,.58-.1*g,.2*g,w*.0001+f*.0003)
    for name in ('leggings','trousers'):
        m=has(name)
        if m is not None: c,r,me,h=wool(m,C[name],dust=.1 if name=='trousers' else .0); put(m,c,r-.06,me,h)
    for name in ('coat','tail','lapel','cuff'):
        m=has(name)
        if m is None: continue
        c,r,me,h=wool(m,C['coat'] if name in('coat','tail') else C['lapel']); g=np.zeros(m.sum()); q=P[m]; p=d['p'][m]
        if name=='lapel': e=d['edge'][m][:,0]; g=np.maximum(line(e,.0095,.0065),line(e,.0185,.0016))
        if name=='cuff': y=p[:,1]; e=np.minimum(.075-y,y+.075); part=np.abs(p[:,1])<.2; g=np.where(ctx['wide_cuff'](d,m),np.maximum(line(e,.011,.008),line(e,.022,.0016)),line(np.minimum(.03-y,y+.03),.006,.004))
        if name=='tail': side=d['side'][m][:,0]; low=(1-d['t'][m][:,0])*.775; e=np.minimum(low,side); g=np.maximum(line(e,.013,.0085),line(e,.025,.0018)); mud=np.clip(1-low/.20,0,1)*fbm(q,16,4,7); c=mix(c,rgb(74,62,48)[None],np.clip(mud*1.5-.25,0,.55))
        if name=='coat': s=ctx['seams'](q); h=h-.0012*s; c=c*(1-.28*s)[:,None]
        braid=np.sin((p[:,0]+p[:,1])*900)*.5+.5; c=mix(c,C['gold_thread'][None]*(.72+.5*braid)[:,None],g); put(m,c,np.where(g>.5,.45,r),.45*g,h+g*(.0008+.0004*braid))
    m=has('waistcoat')
    if m is not None:
        p=d['p'][m]; q=P[m]; x=p[:,0]; y=p[:,1]; f=fbm(q,110,3,4); s=.034; u=(x/s+np.floor(y/s)%2*.5)%1-.5; v=(y/s)%1-.5; r_=np.hypot(u,v); a=np.arctan2(v,u); fl=(r_<.27*(1+.35*np.cos(a*4)))*1.-(r_<.12*(1+.35*np.cos(a*4)))*.6; lat=line(np.abs(u)+np.abs(v),.5,.05,.02); o=np.clip(fl+lat,0,1); c=C['waistcoat'][None]*(.8+.3*f)[:,None]; c=mix(c,C['waistcoat'][None]*1.9+.04,o*.6); pl=line(x,.0165,.002)*(y<1.66); c=c*(1-.5*pl)[:,None]; put(m,c,.62-.16*o,.10*o,o*.0003+f*.0003-pl*.001)
    m=has('shirt')
    if m is not None: p=d['p'][m]; q=P[m]; w=weave(p,1000); f=fbm(q,70,4,4); put(m,C['shirt'][None]*(.82+.10*w+.16*f)[:,None],.88,0,w*.0001+f*.0009)
    m=has('gamcha')
    if m is not None:
        p=d['p'][m]; q=P[m]; w=weave(p,760); s=.026
        def bars(z): z=(z/s)%1; return np.maximum(((z>.0)&(z<.46))*1.,((z>.62)&(z<.68))*.8+((z>.78)&(z<.84))*.8)
        a=bars(p[:,0]); b=bars(p[:,1]); k=(a+b)/2; f=fbm(q,110,3,4); c=mix(C['gamcha'][1][None],C['gamcha'][0][None],k); 
        if 't' in d: tip=np.where(d['end'][m][:,0]>=0,(1-d['t'][m][:,0])*.37,9); tip=np.where(d['t'][m][:,0]>0,tip,9); c=mix(c,C['gamcha'][0][None],(line(tip,.030,.020)+line(tip,.055,.006)).clip(0,1)); alpha_=np.where((tip<.018)&(np.sin(p[:,0]*900)>.1),0,1.)
        else: alpha_=None
        put(m,c*(.80+.14*w+.2*f)[:,None],.9,0,w*.00022+f*.0005,alpha_)
    for name,ro in (('leather',.46),('strap',.5),('corset',.42),('glove',.55),('bootcuff',.5)):
        m=has(name)
        if m is None: continue
        base,worn=C[name]; c,r,me,h=leather(d,m,base,worn,ro); p=d['p'][m]; y=p[:,1]
        if name=='strap': w=ctx['strap_half'](d,m); s=np.maximum(stitches(p[:,0],np.abs(y),w-.0045)*1.,0); c=mix(c,rgb(190,160,112)[None],s*.75); h=h+s*.0006-.0010*line(np.abs(y),w-.0045,.003)*(1-s)
        if name=='corset':
            x=p[:,0]; per=ctx['corset_round']; seam=np.minimum(np.abs(((x/per*10)%1)-.5)*per/10,9); s=line(seam,0,.0026); st=stitches(y,seam,.006); rim=line(np.abs(y),.076,.0035); st2=stitches(x,np.abs(y),.070); c=c*(1-.55*np.maximum(s,rim*.6))[:,None]; c=mix(c,rgb(196,164,112)[None],np.maximum(st,st2)*.7); h=h-.0016*s+.0007*np.maximum(st,st2)-.0006*rim
        put(m,c,r,me,h)
    m=has('boot')
    if m is not None:
        base,worn=C['boot']; c,r,me,h=leather(d,m,base,worn,.42,190); q=P[m]; T=d['p'][m][:,1]; cr=np.exp(-((T-1.0)/.07)**2)*np.sin(T*210+np.sin(q[:,0]*60)*1.5+np.sin(q[:,2]*45)*1.2)*.0022; cr+=np.exp(-((T-.80)/.16)**2)*np.sin(T*90+np.sin(q[:,2]*38)*2)*.0009; toe=np.clip((q[:,2]-.16)/.1,0,1)*np.clip(fbm(q,30,3,5)*2-.7,0,1); c=mix(c,worn[None],toe*.5); mud=np.clip(1-q[:,1]/.10,0,1)*fbm(q,24,4,7); c=mix(c,rgb(86,72,54)[None],np.clip(mud*1.5-.3,0,.6)); put(m,c,r+.25*np.clip(mud,0,.6),me,h+cr)
    m=has('sole')
    if m is not None: q=P[m]; f=fbm(q,40,3,1); put(m,C['sole'][None]*(.7+.6*f)[:,None],.82,0,f*.0006)
    for name,cc,ro in (('gold','gold',.34),('metal','steel',.36)):
        m=has(name)
        if m is not None: q=P[m]; f=fbm(q,60,3,1); dark=np.clip(1-ao[m]*1.25,0,1); put(m,C[cc][None]*(.82+.3*f)[:,None]*(1-.55*dark)[:,None],ro+.18*(f-.5),.30,f*.0002)
    m=has('plate')
    if m is not None:
        q=P[m]; f=fbm(q,26,4,1); e=d['edge'][m][:,0]; scr=np.clip(1-np.abs(noise(q*[1,.25,1],260,3)-.5)*16,0,1)*np.clip(f*2-.7,0,1); rim=1-step(.0062,.0072,e); groove=line(e,.0095,.0022); dark=np.clip(1-ao[m]*1.2,0,1); c=C['steel'][None]*(.78+.34*f)[:,None]; c=c+scr[:,None]*.10; c=mix(c,C['gold'][None]*(.85+.25*f)[:,None],rim); c=c*(1-.5*groove)[:,None]*(1-.5*dark)[:,None]; put(m,c,.36+.22*(f-.5)+.06*scr,.62,rim*.0012-groove*.0008+f*.0007-scr*.0002)
    for name in ('haircap','beardcap'):
        m=has(name)
        if m is None: continue
        p=d['p'][m]; e=d['edge'][m][:,0]; s=noise(np.stack([p[:,0]*900,p[:,1]*9],1),1.,3)*.5+noise(np.stack([p[:,0]*2200,p[:,1]*16],1),1.,7)*.5; lum=.55+.9*s; base=C['hair']; c=base[None]*lum[:,None]
        if name=='haircap': a=np.where(e+(s-.5)*.030>.004,1.,0.)
        else: g2=noise(P[m],700,2)*.5+noise(P[m]*[1,.35,1],900,5)*.5; c=base[None]*(.45+1.0*g2)[:,None]; a=np.where(e*1.0+(g2-.62)*.030>.0,1.,0.); s=g2
        put(m,c,.62+.2*(1-s),0,s*.0011,a)
    # The pictures already hold a part of the shadow, so deep folds look deep in any light.
    small=d['k']==kind('gold'); ao[small]=np.maximum(ao[small],.72); k=(.45+.55*ao)[:,None]; hk=(d['k']==kind('beardcap'))|(d['k']==kind('haircap')); k[hk]=.75+.25*ao[hk][:,None]; sk=(d['k']==kind('skin')); k[sk]=.72+.28*ao[sk][:,None]; col=np.clip(col*np.where(metal[:,None]>.5,1,k),0,1); rough=np.clip(rough,.08,1); return col,rough,metal,high,alpha
def skin(d,m,ctx,put):
    J=ctx['J']; C=ctx['colors']; q=d['P'][m]; N=d['N'][m]; ao=d['ao'][m]; L=J['lips']; base=C['skin']; woman=ctx['woman']
    def spot(c,r): return np.exp(-(((q-np.asarray(c))/np.asarray(r))**2).sum(1))
    big=fbm(q,18,4,1); fine=fbm(q,160,3,2); pore=noise(q,1500,5); c=base[None]*(.95+.09*big+.05*fine)[:,None]
    redden=lambda k: np.array([1.0,1-.42*k,1-.40*k])
    red=np.zeros(len(q))
    for s in (1,-1):
        red+=spot([s*.062,L['y']+.045,L['z']-.055],[.030,.026,.05])*(.20 if woman else .16); red+=spot([s*.115,2.20,L['ear']],[.02,.05,.05])*.16
    red+=spot(J['nose'],[.022,.018,.03])*.30+spot([0,L['y']-.055,L['z']-.02],[.03,.02,.04])*.12; c=c*np.stack([np.ones(len(q)),1-.50*red,1-.46*red],1)
    for s,k in (('l',1),('r',-1)):
        e,r=J['eye_'+s]; rel=q-e; dist=np.linalg.norm(rel,axis=1); near=np.exp(-((rel[:,0]/.034)**2+((rel[:,1]-.004)/.022)**2))*(rel[:,2]>0); c=mix(c,c*np.array([[.74,.62,.60]]),near*(.34 if woman else .34)); under=np.exp(-((rel[:,0]/.026)**2+((rel[:,1]+.021)/.007)**2)); c=mix(c,c*np.array([[.82,.74,.76]]),under*.35)
        rim=np.clip(1.25-(dist-r)/.0021,0,1)*(rel[:,2]>.004); upper=rel[:,1]>-.001; lashes=rim*np.where(upper,1.0,.42 if woman else .25); c=mix(c,np.array([[.045,.028,.024]]),np.clip(lashes*(1.25 if woman else .75),0,1))
        if woman: wing=np.exp(-(((rel[:,0]*k-.026)/.010)**2+((rel[:,1]-.004-.30*(rel[:,0]*k-.020))/.0026)**2))*(rel[:,2]>-.01); c=mix(c,np.array([[.05,.03,.026]]),np.clip(wing*1.1,0,.85)*(rel[:,0]*k>.016)); lid=np.exp(-((rel[:,0]/.026)**2+((rel[:,1]-.015)/.008)**2)); c=mix(c,c*np.array([[.80,.60,.52]]),lid*.34)
    # Brows, drawn hair by hair from the front.
    b=sample(ctx['brows'],np.stack([(q[:,0]+.11)/.22,(q[:,1]-ctx['brow_y']+.11)/.22],1))*(N[:,2]>.05); c=mix(c,C['hair'][None]*1.1,np.clip(b*.92,0,1))
    # Lips.
    lip=sample(ctx['lips'],d['uv0'][m]); lip=step(.18,.62,lip); crease=np.exp(-((q[:,1]-L['y']+ .0)/.0016)**2)*(np.abs(q[:,0])<L['x']*1.02)*(q[:,2]>L['z']-.05); wr=noise(np.stack([q[:,0]*900,q[:,1]*60],1),1.,4); lc=C['lips'][None]*(.90+.16*wr)[:,None]; lc=lc*(1+.16*np.clip((L['y']-q[:,1])/.012,0,1))[:,None]; c=mix(c,lc,lip*(.88 if woman else .62)); c=mix(c,c*.42,crease*.55)
    # Shadow of a beard, and the skin under the hair.
    if ctx.get('beard_line') is not None: g=ctx['beard_line'](q); s=step(-.016,.006,g); c=mix(c,C['hair'][None]*1.15,s*(.55+.35*(noise(q,1100,9)>.45)))
    g=ctx['hair_line'](q); s=step(-.006,.010,g)*(q[:,1]>2.05); c=mix(c,C['hair'][None]*.9,s*.95)
    r=.50-.10*spot(J['nose'],[.03,.03,.04])-.06*spot([0,2.30,L['z']-.02],[.06,.03,.05])-.10*lip*(1 if woman else .3)+.08*(fine-.5)+.10*red; h=pore*.00009+fine*.00022-crease*.0006+b*.0004-wr*lip*.00025
    # Nails are left out: gloves and fists hide them.
    put(m,c,r,0,h)
def brows(J,woman,seed=3):
    from PIL import Image,ImageDraw,ImageFilter
    n=2200; im=Image.new('L',(n,n),0); dr=ImageDraw.Draw(im); r=np.random.default_rng(seed); y0=J['eye_l'][0][1]
    px=lambda x,y:((x+.11)/.22*n,n-(y-y0+.11)/.22*n)
    for s in (1,-1):
        ex=abs(J['eye_l'][0][0]); X=np.array([-.027,-.016,.002,.018,.031,.039]) if woman else np.array([-.028,-.016,.002,.018,.032,.041]); Y=np.array([.0300,.0318,.0352,.0368,.0325,.0265]) if woman else np.array([.0235,.0262,.0300,.0315,.0275,.0215]); W=np.array([.0050,.0062,.0058,.0046,.0028,.0010]) if woman else np.array([.0068,.0088,.0086,.0070,.0046,.0018]); ang=np.array([.95,.55,.22,.0,-.32,-.55])
        for i in range(520 if woman else 760):
            t=r.uniform(-.027,.039); yy=np.interp(t,X,Y); w=np.interp(t,X,W); a=np.interp(t,X,ang)+r.normal(0,.14); o=r.uniform(-.5,.5)*w; L=r.uniform(.0045,.0085)*(1 if woman else 1.15); x1=ex+t; p1=yy+o-.0006; pts=[]
            a=a-np.sign(o)*.25*abs(o)/w*2
            for q in np.linspace(0,1,5): aa=a-q*.35; pts.append(px(s*(x1+np.cos(aa)*L*q),y0+p1+np.sin(aa)*L*q))
            dr.line(pts,fill=int(r.uniform(120,235)),width=r.integers(2,5))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)),float)/255
def strand_tile(w=512,h=512,seed=2,base=np.array([.05,.035,.03]),count=640):
    """One picture of many thin hairs, thinner towards the tips. All cards use it."""
    from PIL import Image,ImageDraw,ImageFilter
    r=np.random.default_rng(seed); S=3; im=Image.new('L',(w*S,h*S),0); val=Image.new('L',(w*S,h*S),90); d=ImageDraw.Draw(im); v=ImageDraw.Draw(val); back=Image.new('L',(w*S,h*S),0)
    for i in range(count):
        x=r.uniform(0,w*S); L=(.52+.48*r.beta(2.2,1.3))*h*S; dx=r.normal(0,7*S); ph=r.uniform(0,6.28); am=r.uniform(0,3.5*S); k=r.uniform(1.4,3.4); ys=np.linspace(r.uniform(-2,.03*h*S) if r.random()<.92 else r.uniform(0,.3)*h*S,L,26); th=r.uniform(1.6,4.6)*S/1.5; sh=int(np.clip(r.normal(128,42),30,250))
        xs=x+dx*(ys/h/S)**2+am*np.sin(ys/h/S*k*3+ph)
        for a in range(25):
            t=a/25; ww=max(1,int(th*(1-t**2.5*.85))); seg=[(xs[a],ys[a]),(xs[a+1],ys[a+1])]; d.line(seg,fill=255,width=ww); v.line(seg,fill=sh,width=ww+1)
    A=np.asarray(im.resize((w,h),Image.LANCZOS),float)/255; X=np.asarray(val.filter(ImageFilter.GaussianBlur(1)).resize((w,h),Image.LANCZOS),float)/255; y=np.linspace(0,1,h)[:,None]; lum=(.45+1.15*X)*(.72+.45*y); c=base[None,None]*lum[...,None]; rough=.60+.22*(1-X); gx=np.gradient(X,axis=1)*3.2; nz=np.sqrt(np.clip(1-np.clip(gx,-.7,.7)**2,0,1)); nrm=np.stack([np.clip(-gx,-.7,.7)*.5+.5,np.full_like(gx,.5),nz*.5+.5],2); return np.clip(c,0,1),np.clip(A*1.25,0,1),rough,nrm
