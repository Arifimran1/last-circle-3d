"""The human body: shape from MakeHuman targets (CC0), then posed onto the bones of the game."""
import numpy as np, gzip, json, os, functools
D='/home/claude/hero/mpfb/src/mpfb/data/'
T=D+'targets/'
@functools.lru_cache(None)
def base():
    V=[];UV=[];F=[];FT=[];G=[];names=[];cur=-1
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v': V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt': UV.append([float(x) for x in p[1:3]])
        elif p[0]=='g':
            if p[1] not in names: names.append(p[1])
            cur=names.index(p[1])
        elif p[0]=='f':
            a=[x.split('/') for x in p[1:]]
            if len(a)==3: a.append(a[2])
            F.append([int(x[0])-1 for x in a]); FT.append([int(x[1])-1 for x in a]); G.append(cur)
    return np.array(V),np.array(UV),np.array(F),np.array(FT),np.array(G),names
@functools.lru_cache(None)
def target(name):
    path=T+name+'.target.gz'
    if not os.path.exists(path): raise FileNotFoundError(path)
    idx=[];d=[]
    for l in gzip.open(path,'rt'):
        if l[0]=='#' or not l.strip(): continue
        p=l.split(); idx.append(int(p[0])); d.append([float(x) for x in p[1:4]])
    return np.array(idx,int),np.array(d).reshape(-1,3)
def add(V,name,w):
    if abs(w)<1e-5: return
    i,d=target(name)
    if len(i): V[i]+=d*w
def mixes(value,low,mid,high):
    return [(low,1-value*2),(mid,value*2)] if value<.5 else [(mid,2-value*2),(high,value*2-1)]
def shape(s):
    """s: gender ('female'/'male'), muscle, weight, proportions, height, cup, firm, race {..}, details {..}"""
    V=base()[0].copy(); g=s['gender']; age=s.get('age','young')
    for race,w in s['race'].items(): add(V,f'macrodetails/{race}-{g}-{age}',w)
    for m,mw in mixes(s['muscle'],'minmuscle','averagemuscle','maxmuscle'):
        for f,fw in mixes(s['weight'],'minweight','averageweight','maxweight'):
            k=mw*fw
            if k<1e-4: continue
            add(V,f'macrodetails/universal-{g}-{age}-{m}-{f}',k)
            p=s.get('proportions',.5)
            if p>.5: add(V,f'macrodetails/proportions/{g}-{age}-{m}-{f}-idealproportions',k*(p*2-1))
            h=s.get('height',.5)
            if h>.5: add(V,f'macrodetails/height/{g}-{age}-{m}-{f}-maxheight',k*(h*2-1))
            if h<.5: add(V,f'macrodetails/height/{g}-{age}-{m}-{f}-minheight',k*(1-h*2))
            if g=='female':
                for c,cw in mixes(s.get('cup',.5),'mincup','averagecup','maxcup'):
                    for r,rw in mixes(s.get('firm',.7),'minfirmness','averagefirmness','maxfirmness'):
                        n=f'breast/{g}-{age}-{m}-{f}-{c}-{r}'
                        if os.path.exists(T+n+'.target.gz'): add(V,n,k*cw*rw)
    for name,w in s.get('details',{}).items():
        # "l-x" names are mirrored on their own.
        if name.startswith('*'):
            folder,rest=name[1:].split('/',1)
            for side in 'lr': add(V,f'{folder}/{side}-{rest}',w)
        else: add(V,name,w)
    return V
GROUPS=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
def members(g): return np.concatenate([np.arange(a,b+1) for a,b in GROUPS[g]])
RIG=json.load(open(D+'rigs/standard/rig.game_engine.json')); WJ=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
def joint(V,name): return V[members(name)].mean(0)
def rig(V):
    out={}
    for k,b in RIG.items():
        if k=='Root': continue
        out[k]=(joint(V,b['head']['cube_name']),joint(V,b['tail']['cube_name']),b.get('parent'))
    return out
@functools.lru_cache(None)
def weights():
    names=[k for k in RIG if k!='Root']; W=np.zeros((19158,len(names)))
    for j,k in enumerate(names):
        for i,w in WJ[k]: W[i,j]=w
    s=W.sum(1,keepdims=True); return names,W/np.maximum(s,1e-9),s[:,0]
def frame(y,hint):
    y=y/np.linalg.norm(y); z=hint-y*hint.dot(y); z/=np.linalg.norm(z); return np.stack([np.cross(y,z),y,z],1)
def rot(axis,a):
    axis=np.asarray(axis,float); axis=axis/np.linalg.norm(axis); K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
# The bones of the game.
ARM_SPREAD,LEG_SPREAD=.72,.13
def pose(V,s,curl=1.0):
    """Returns the body standing like the game wants it, and where its joints are."""
    scale=s.get('tall',2.42)/(V[:13380,1].max()-V[:13380,1].min()); V=(V-[0,V[:13380,1].min(),0])*scale
    # Stand upright: the head comes back over the hips.
    R=rig(V); hy=(R['thigh_l'][0][1]+R['thigh_r'][0][1])/2; hz=R['thigh_l'][0][2]; back=s.get('head_back',.05); V=V.copy(); rise=np.clip((V[:,1]-hy)/(R['head'][0][1]-hy),0,1.0); V[:,2]-=back*rise**1.5
    R=rig(V); names,W,_=weights(); M={}
    J={}
    wide=s.get('wide',1.0)
    # The legs of the game have a fixed length. Everything above follows the hips.
    hip=(R['thigh_l'][0]+R['thigh_r'][0])/2; hipx=.118
    lift=1.2-hip[1]; zmove=-(R['thigh_l'][0][2])
    up=np.array([0,lift,zmove])
    def place(name,A,to_from,to_to,hint_from,hint_to,wide=1.0,deep=None):
        a,b=A; f=frame(b-a,np.array(hint_from,float)); t=frame(to_to-to_from,np.array(hint_to,float)); k=np.linalg.norm(to_to-to_from)/np.linalg.norm(b-a)
        L=t@np.diag([wide,k,deep or wide])@f.T; M[name]=(L,to_from-L@a)
    for k in ['pelvis','spine_01','spine_02','spine_03','neck_01','head','clavicle_l','clavicle_r']: M[k]=(np.eye(3),up.copy())
    for side,x in (('l',1),('r',-1)):
        H=np.array([x*hipx,1.2,0]); d=np.array([x*np.sin(LEG_SPREAD),-np.cos(LEG_SPREAD),0]); K=H+d*.55; A=H+d*1.1
        place('thigh_'+side,(R['thigh_'+side][0],R['calf_'+side][0]),H,K,[0,0,1],[0,0,1])
        place('calf_'+side,(R['calf_'+side][0],R['foot_'+side][0]),K,A,[0,0,1],[0,0,1])
        # The foot points straight ahead and stays flat.
        a=R['foot_'+side][0]; toe=R['ball_'+side][1]; d2=toe-a; yaw=np.arctan2(d2[0],d2[2]); Ry=rot([0,1,0],x*.1-yaw); k=.1/max(.04,a[1]) if False else 1.0
        L=Ry; M['foot_'+side]=M['ball_'+side]=(L,A-L@a)
        # Arms.
        S=R['upperarm_'+side][0]+up; d=np.array([x*np.sin(ARM_SPREAD),-np.cos(ARM_SPREAD),0]); u=np.linalg.norm(R['lowerarm_'+side][0]-R['upperarm_'+side][0]); l=np.linalg.norm(R['hand_'+side][0]-R['lowerarm_'+side][0])
        E_=S+d*u; W_=S+d*(u+l); J[side]=(S,E_,W_,u,l)
        up_hint=np.cross(R['lowerarm_'+side][0]-R['upperarm_'+side][0],R['hand_'+side][0]-R['lowerarm_'+side][0])
        # The elbow bends forwards. Its axis is x of the body.
        place('upperarm_'+side,(R['upperarm_'+side][0],R['lowerarm_'+side][0]),S,E_,up_hint,np.cross(d,[0,0,1]))
        # Forearm: turned so that the thumb points forward.
        h=R['hand_'+side][0]; thumb=R['index_01_'+side][0]-R['pinky_01_'+side][0]
        place('lowerarm_'+side,(R['lowerarm_'+side][0],h),E_,W_,thumb,[0,0,1])
        knuckle=(R['middle_01_'+side][0]+R['ring_01_'+side][0])/2
        fh=frame(knuckle-h,thumb); th=frame(d,np.array([0,0,1.])); L=th@fh.T; M['hand_'+side]=(L,W_-L@h)
        # Fingers curl around a grip.
        palm=np.cross(th[:,1],th[:,2]); inward=-x*np.array([np.cos(ARM_SPREAD),np.sin(ARM_SPREAD)*x,0]); inward=np.array([-x*np.cos(ARM_SPREAD),-np.sin(ARM_SPREAD),0])
        for fi,angles in (('index',s.get('index',[.75,1.0,.6])),('middle',[1.0,1.15,.75]),('ring',[1.05,1.2,.8]),('pinky',[1.1,1.2,.8])):
            L0,t0=M['hand_'+side]
            total=0
            prevL,prevt=L0,t0
            for n,a in enumerate(angles,1):
                b=f'{fi}_0{n}_{side}'; head=R[b][0]; at=prevL@head+prevt
                axis=np.cross(d,inward)
                total+=a*curl; L=rot(axis,total)@L0; M[b]=(L,at-L@head); prevL,prevt=M[b]
        L0,t0=M['hand_'+side]; prevL,prevt=L0,t0; total=0
        for n,a in enumerate([.25,.45,.5],1):
            b=f'thumb_0{n}_{side}'; head=R[b][0]; at=prevL@head+prevt; total+=a*curl
            L=rot(np.cross(d,inward),total)@rot(d,-x*.35*curl)@L0; M[b]=(L,at-L@head); prevL,prevt=M[b]
    out=np.zeros_like(V)
    for j,k in enumerate(names):
        L,t=M[k]; w=W[:,j:j+1]
        if w.any(): out+=w*(V@L.T+t)
    none=W.sum(1)<.5; out[none]=V[none]+up
    J['neck']=R['neck_01'][0]+up; J['head']=R['head'][0]+up; J['scale']=scale; J['M']=M; J['R']=R
    return out,J
BONES=['hips','chest','head','arm_r','hand_r','arm_l','hand_l','thigh_r','shin_r','foot_r','thigh_l','shin_l','foot_l','wrist_r','wrist_l']
def game_weights(W=None):
    names,W0,_=weights(); W=W0 if W is None else W; out=np.zeros((len(W),len(BONES)))
    def put(n,b,k=1.0): out[:,BONES.index(b)]+=W[:,names.index(n)]*k
    put('pelvis','hips'); put('spine_01','hips',.7); put('spine_01','chest',.3); put('spine_02','hips',.15); put('spine_02','chest',.85); put('spine_03','chest')
    put('neck_01','head',.45); put('neck_01','chest',.55); put('head','head')
    for s in 'lr':
        put('clavicle_'+s,'chest',.8); put('clavicle_'+s,'arm_'+s,.2); put('upperarm_'+s,'arm_'+s); put('lowerarm_'+s,'hand_'+s); put('hand_'+s,'wrist_'+s)
        for f in ['index','middle','ring','pinky','thumb']:
            for n in '123': put(f'{f}_0{n}_{s}','wrist_'+s)
        put('thigh_'+s,'thigh_'+s); put('calf_'+s,'shin_'+s); put('foot_'+s,'foot_'+s); put('ball_'+s,'foot_'+s)
    return out/np.maximum(out.sum(1,keepdims=True),1e-9)
WOMAN=dict(gender='female',race={'caucasian':.55,'asian':.25,'african':.2},muscle=.7,weight=.5,proportions=1.0,height=.62,cup=.5,firm=.8,tall=2.50,details={
  'head/head-oval':.5,'head/head-fat-decr':.15,'*cheek/cheek-bones-incr':.35,'*cheek/cheek-volume-decr':.25,'nose/nose-scale-horiz-decr':.45,'nose/nose-point-width-decr':.35,'nose/nose-width3-decr':.3,'nose/nose-point-up':.15,'nose/nose-flaring-decr':.3,'nose/nose-hump-decr':.3,
  'mouth/mouth-lowerlip-volume-incr':.45,'mouth/mouth-upperlip-volume-incr':.35,'mouth/mouth-upperlip-height-incr':.25,'mouth/mouth-lowerlip-height-incr':.2,'mouth/mouth-angles-up':.5,'mouth/mouth-scale-horiz-incr':.12,
  '*eyes/eye-scale-incr':.45,'*eyes/eye-height2-incr':.45,'*eyes/eye-height1-incr':.28,'*eyes/eye-height3-incr':.30,'*eyes/eye-corner2-up':.15,'*eyes/eye-bag-decr':.5,'chin/chin-width-decr':.45,'chin/chin-bones-decr':.3,'chin/chin-prominent-incr':.1,'eyebrows/eyebrows-angle-down':.1,'eyebrows/eyebrows-trans-up':.3,
  'neck/measure-neck-circ-decr':.15,'torso/measure-waist-circ-decr':.25,'hip/hip-scale-horiz-incr':.15,'*legs/lowerleg-muscle-incr':.2})
MAN=dict(gender='male',race={'caucasian':.6,'asian':.1,'african':.3},muscle=.78,weight=.54,proportions=.95,height=.6,tall=2.56,details={
  'head/head-rectangular':.35,'head/head-square':.15,'*cheek/cheek-bones-incr':.35,'chin/chin-prominent-incr':.25,'chin/chin-width-incr':.2,'chin/chin-bones-incr':.25,'nose/nose-hump-incr':.15,'nose/nose-scale-depth-incr':.2,'nose/nose-width1-decr':.2,'nose/nose-scale-horiz-decr':.15,
  'eyebrows/eyebrows-trans-down':.05,'eyebrows/eyebrows-trans-forward':.25,'mouth/mouth-lowerlip-volume-incr':.15,'*eyes/eye-scale-incr':.35,'*eyes/eye-height2-incr':.55,'*eyes/eye-height1-incr':.3,'*eyes/eye-height3-incr':.3,'neck/measure-neck-circ-incr':.15,'torso/torso-vshape-incr':.3,'torso/measure-shoulder-dist-incr':.1,'stomach/stomach-tone-incr':.3})
