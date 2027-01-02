import sys,json,numpy as np,struct,os,time
import captain,duelist,hair,bake,shade
from parts import *
from PIL import Image
from scipy.spatial import cKDTree
OUT='/home/claude/hero/out/'
def eyes(J):
    r=[]
    for s in 'lr':
        c,R=J['eye_'+s]; th=np.linspace(0,1.12,11); R=R*.975; ph=np.linspace(0,2*np.pi,25); D=np.array([[[np.sin(a)*np.cos(b),np.sin(a)*np.sin(b),np.cos(a)] for b in ph] for a in th]); g=grid(c+D*R,False,dir=D,p=D[...,:2]); g=weld(g,1e-7); g=g if (g.normals()[:,2]).mean()>0 else flip(g); g.a['k']=np.full((len(g.V),1),kind('eye')); W=np.zeros((len(g.V),15)); W[:,body.BONES.index('head')]=1; g.a['w']=W; r.append(g)
    return join(*r)
def make(name,size=2048):
    woman=name=='duelist'; mod=duelist if woman else captain; o,B,J,fine=mod.build(); hr,H,tie=(hair.woman if woman else hair.man)(B,J)
    # Skin that can be seen.
    sk=fine.smooth(1,.35); ins=sample(mask('inside-mouth'),sk.a['uv0']); g=J['line'](sk.V); y=sk.V[:,1]; ax=np.abs(sk.V[:,0]); headpart=(y>(1.955 if woman else 1.90))&(ax<(.10 if woman else .15)+np.maximum(0,y-2.05)*3); vis=headpart&~((g>.024)&(y>2.1))
    f=np.where(vis,1.,-1.); keepF=(f[sk.F]>0).all(1)
    keepF&=~((ins[sk.F]>.5).all(1)); face=sk.keep(keepF); face.a['k']=np.full((len(face.V),1),kind('skin')); parts=dict(skin=face,eyes=eyes(J))
    if not woman: hand=np.ravel(sk.a['hand'])>.12; hd=sk.keep(hand[sk.F].all(1)); hd.a['k']=np.full((len(hd.V),1),kind('skin')); parts['hands']=hd
    parts.update(o); parts.update(hr)
    NB=15+16+4; slots=8; top,low=1.25,(.55 if woman else .50); mid=(top+low)/2; bones=[]
    for j in range(slots):
        a=j*2*np.pi/slots; d=np.array([np.sin(a),0,np.cos(a)]); R1=(.185 if woman else .205)+(.03*abs(np.sin(a))); bones.append(dict(name=f'cloth{j}a',parent=0,at=(d*R1+[0,top+.005,0]).tolist())); 
    for j in range(slots): a=j*2*np.pi/slots; d=np.array([np.sin(a),0,np.cos(a)]); R1=(.185 if woman else .205)+(.03*abs(np.sin(a)))+.05; bones.append(dict(name=f'cloth{j}b',parent=15+j,at=(d*R1+[0,mid,0]).tolist()))
    if woman:
        core=[tie+np.array([0,.02,-.05]),tie+np.array([0,-.06,-.105]),tie+np.array([0,-.21,-.10]),tie+np.array([0,-.35,-.105])]
        for i,c in enumerate(core): bones.append(dict(name=f'tail{i}',parent=2 if i==0 else 15+16+i-1,at=c.tolist()))
    def hang(m,fixed=None):
        V=m.V; a=np.arctan2(V[:,0],V[:,2]) if fixed is None else np.full(len(V),fixed); s=(a/(2*np.pi)*slots)%slots; i=np.floor(s).astype(int)%slots; t=s-np.floor(s); d=np.clip((top-V[:,1])/(top-low),0,1); hip=np.clip(1-d/.06,0,1); lower=np.clip((d-.38)/.26,0,1); W=np.zeros((len(V),NB)); W[:,0]=hip; r=np.arange(len(V)); 
        for q,w in ((i,1-t),((i+1)%slots,t)): W[r,15+q]+=w*(1-hip)*(1-lower); W[r,15+8+q]+=w*(1-hip)*lower
        m.a['w']=W
    for n,m in parts.items():
        if n.startswith(('tail_','panel_')): hang(m)
        elif n=='ends' and woman: k=m.V[m.V[:,1]>1.15].mean(0); hang(m,np.arctan2(k[0],k[2]))
        else: m.a['w']=np.concatenate([m.a['w'],np.zeros((len(m.V),NB-15))],1)
        if 'chain' in m.a and woman:
            c=m.a['chain'][:,0]; on=c>0; s=np.clip(c*3.2-.1,0,3); i=np.minimum(np.floor(s).astype(int),2); t=s-i; W=m.a['w']; r=np.nonzero(on)[0]; W[r]=0; W[r,31+i[r]]=1-t[r]; W[r,31+i[r]+1]+=t[r]
    # Loose cloth bends over a longer distance than the arm or the leg inside it.
    for n,t in (('shirt',26),('coat',18),('top',8),('trousers',14),('leggings',8)):
        if n in parts:
            m=parts[n]; A=m.matrix(); W=m.a['w']
            for _ in range(t): W=(W+A@W)/2
            m.a['w']=W/W.sum(1,keepdims=True)
    # What the materials need to know.
    L=J['lips']; ctx=dict(J=J,woman=woman,brows=shade.brows(J,woman),brow_y=J['eye_l'][0][1],lips=mask('lips'),hair_line=J['line'],beard_line=None if woman else J['jaw'],err={'skin':.16,'eyes':.5,'haircap':.9,'beardcap':.9,'buttons':.6,'buckle':.5,'gloves':1.3,'hands':1.1,'shirt':1.25,'boot_l':1.2,'boot_r':1.2,'leggings':1.6,'trousers':1.6,'panel_back':1.5,'panel_front':1.5,'tail_l':1.5,'tail_r':1.5},tile=(.60,.60),no_shadow=('eyes',),
      keys=dict(k=1,p=2,edge=1,side=1,low=1,t=1,end=1,dir=3,uv0=2,inner=1))
    half=lambda n: dict(strap=.0275 if not woman else .017).get(n,.0155 if 'bootstrap' in n else .012 if 'bstrap' in n else .013 if 'ankle' in n else .011 if 'brband' in n else .02)
    ctx['strap_half']=lambda d,m: np.array([half(n) for n in d['names']])[d['part'][m]]
    ctx['wide_cuff']=lambda d,m: np.array([n.startswith('cuff') for n in d['names']])[d['part'][m]]
    lin=lambda *c: np.array(c,float)/255
    if woman:
        b=o['top'].border(); q=o['top'].V[b]; q=q[(np.abs(q[:,0])>.13)&(q[:,1]>1.5)]; tr=cKDTree(q); ctx['arm_edge']=lambda p: tr.query(p)[0]; r=o['corset'].a['p'][:,0]; ctx['corset_round']=np.ptp(r)
        ctx['colors']=dict(skin=lin(202,154,124),lips=lin(178,86,80),hair=lin(48,33,27),iris=(lin(92,56,28),lin(140,92,48)),ivory=lin(232,222,198),teal=lin(18,92,92),gold_thread=lin(214,172,92),crimson=lin(158,26,36),leggings=lin(92,60,62),boot=(lin(66,40,28),lin(132,92,62)),bootcuff=(lin(98,58,36),lin(160,112,74)),strap=(lin(98,58,36),lin(164,116,78)),leather=(lin(92,54,34),lin(156,108,72)),corset=(lin(84,48,32),lin(150,100,66)),glove=(lin(56,36,28),lin(112,78,56)),sole=lin(34,28,24),gold=lin(232,186,104),steel=lin(186,190,196))
    else:
        ct=o['coat']; a=ct.a['arm'].sum(1); q=ct.V[np.abs(a-.5)<.10]; tr=cKDTree(q); ctx['seams']=lambda p: np.maximum(shade.line(p[:,0],0,.0035)*(p[:,2]<0)*(np.abs(p[:,0])<.1),shade.line(np.minimum(np.abs(np.arctan2(p[:,0],p[:,2])-1.75),np.abs(np.arctan2(p[:,0],p[:,2])+1.75))*.2,0,.003)*(p[:,1]<1.62))
        ctx['colors']=dict(skin=lin(172,126,98),lips=lin(150,92,80),hair=lin(52,37,29),iris=(lin(74,46,26),lin(118,78,44)),coat=lin(54,60,76),lapel=lin(42,46,58),gold_thread=lin(206,164,88),waistcoat=lin(108,26,34),shirt=lin(230,220,196),trousers=lin(72,60,50),gamcha=(lin(176,30,34),lin(236,226,206)),boot=(lin(70,42,28),lin(136,96,64)),bootcuff=(lin(104,64,40),lin(164,116,76)),strap=(lin(104,62,38),lin(168,120,80)),leather=(lin(84,50,32),lin(150,104,68)),sole=lin(32,26,22),gold=lin(232,186,104),steel=lin(186,190,196))
    detail={n:1.0 for n in parts}; detail.update(hands=1.5,skin=2.5,eyes=3.2,haircap=1.5,beardcap=1.6,leggings=.45,trousers=.5,shirt=1.0 if woman else .8,waistcoat=1.15,lapell=1.3,lapelr=1.3,collar=1.3,corset=1.15,plate_l=1.3,plate_r=1.3,strap=1.15)
    for n in parts:
        if n.startswith('pauldron'): detail[n]=1.25
    cards=[n for n in ('hair','beard') if n in parts]
    R=bake.build(parts,detail,OUT+name,shade.shade,ctx,cards=cards)
    # The strands.
    tp=R['tile']; x0,y0=tp.min(0); x1,y1=tp.max(0); col,al,ro,nr=shade.strand_tile(base=ctx['colors']['hair']*1.0); S=bake.SIZE; px=[int(np.ceil(x0*S))+1,int(np.ceil(y0*S))+1,int(x1*S)-1,int(y1*S)-1]; w,h=px[2]-px[0],px[3]-px[1]; rs=lambda a: np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).resize((w,h),Image.LANCZOS),float)/255
    R['pictures']['color'][px[1]:px[3],px[0]:px[2]]=np.concatenate([rs(col),rs(al)[...,None]],2); R['pictures']['normal'][px[1]:px[3],px[0]:px[2]]=rs(nr); R['pictures']['rest'][px[1]:px[3],px[0]:px[2]]=np.stack([np.ones((h,w)),rs(ro),np.zeros((h,w))],2); print('strand picture',w,h)
    V=[R['V']];F=[R['F']];UV=[R['UV']];N=[R['N']];W=[R['w']];SH=[np.ones(len(R['V']))]; off=len(R['V']); sep=len(R['F'])
    alpha_parts=[R['names'].index(n) for n in ('haircap','beardcap','ends') if n in R['names']]; aF=np.isin(R['part'],alpha_parts)
    for n in cards:
        m=parts[n]; u=m.a['p']; uv=np.stack([(px[0]+2+np.clip(u[:,0],0,1)*(w-4))/S,(px[1]+2+np.clip(u[:,1],0,1)*(h-4))/S],1); V.append(m.V);F.append(m.F+off);UV.append(uv);nn=m.a['hn']/np.linalg.norm(m.a['hn'],axis=1,keepdims=True); N.append(nn); W.append(m.a['w']); SH.append(np.clip((.78+m.a['t'][:,0]*.7)*(.62+.38*np.clip(u[:,1]*2.2,0,1)),.2,1.25)/1.25*1.0); off+=len(m.V)
    SH[0]=SH[0]/1.25; V=np.concatenate(V);UV=np.concatenate(UV);N=np.concatenate(N);W=np.concatenate(W);SH=np.concatenate(SH); solid=R['F'][~aF]; soft=np.concatenate([R['F'][aF]]+F[1:])
    save(name,V,N,UV,W,SH,solid,soft,bones,J,R); return R
def far_model(V,N,UV,W,F,target):
    """The same points, but fewer triangles."""
    import meshoptimizer as mo,simp
    return simp.simplify(F,V,np.concatenate([N,UV*4],1),np.full(5,.006),target*3,.06,mo.SIMPLIFY_ERROR_ABSOLUTE)
def save(name,V,N,UV,W,SH,solid,soft,bones,J,R):
    far=far_model(V,N,UV,W,solid,5200); print('points',len(V),'near',len(solid),'+ hair',len(soft),'far',len(far)); far_soft=far_model(V,N,UV,W,soft,900) if len(soft) else soft; print('far hair',len(far_soft))
    o=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,o,1); w/=w.sum(1,keepdims=True); wi=np.round(w*255).astype(int); wi[:,0]+=255-wi.sum(1)
    lo=V.min(0); size=(V.max(0)-lo).max(); q=np.round((V-lo)/size*65535).astype('<u2'); nn=np.round(np.clip(N,-1,1)*127).astype('i1'); sh=np.round(np.clip(SH,0,1)*255).astype('u1'); uv=np.round(np.clip(UV,0,1)*65535).astype('<u2')
    idx=np.concatenate([solid.ravel(),soft.ravel(),far.ravel(),far_soft.ravel()]).astype('<u4' if len(V)>65535 else '<u2'); pad=lambda b: b+b'\0'*(-len(b)%4)
    blocks=[pad(np.concatenate([q,np.zeros((len(q),1),'<u2')],1).tobytes()),pad(np.concatenate([nn,np.zeros((len(nn),1),'i1')],1).tobytes()),pad(uv.tobytes()),pad(o.astype('u1').tobytes()),pad(wi.astype('u1').tobytes()),pad(sh.tobytes()),pad(idx.tobytes())]
    S_=dict(points=len(V),low=[float(x) for x in lo],size=float(size),solid=int(solid.size),soft=int(soft.size),far=int(far.size),far_soft=int(far_soft.size),wide=bool(len(V)>65535),bones=[dict(parent=b['parent'],at=[round(x,4) for x in b['at']]) for b in bones],shoulder=[float(x) for x in J['l'][0]],upper=float(J['l'][3]),lower=float(J['l'][4]),neck=[float(x) for x in J['neck']],sizes=[len(b) for b in blocks])
    hd=json.dumps(S_).encode(); hd+=b' '*(-len(hd)%4); open(OUT+name+'.hero','wb').write(struct.pack('<I',len(hd))+hd+b''.join(blocks))
    im=lambda a,mode: Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),mode)
    for s in (2048,1024):
        c=im(R['pictures']['color'],'RGBA'); n=im(R['pictures']['normal'],'RGB'); r=im(R['pictures']['rest'],'RGB')
        if s!=2048: c,n,r=[x.resize((s,s),Image.LANCZOS) for x in (c,n,r)]
        c.save(OUT+f'{name}_color_{s}.webp',quality=82,alpha_quality=80,method=6); n.save(OUT+f'{name}_normal_{s}.webp',quality=82,method=6); r.save(OUT+f'{name}_rest_{s}.webp',quality=78,method=6)
    print({f:os.path.getsize(OUT+f)//1024 for f in sorted(os.listdir(OUT)) if f.startswith(name)})
if __name__=='__main__':
    for n in (sys.argv[1:] or ['duelist','captain']): make(n)
