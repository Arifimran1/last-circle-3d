"""Clothes: pieces of the body surface, cut along smooth lines, moved outwards, and then draped with the cloth simulation of Blender."""
import numpy as np, bpy, body
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree
class Mesh:
    """Triangles with values at every corner point."""
    def __init__(s,V,F,**a): s.V=np.asarray(V,float); s.F=np.asarray(F,int); s.a={k:np.asarray(v,float) for k,v in a.items()}
    def copy(s): return Mesh(s.V.copy(),s.F.copy(),**{k:v.copy() for k,v in s.a.items()})
    def normals(s):
        n=np.cross(s.V[s.F[:,1]]-s.V[s.F[:,0]],s.V[s.F[:,2]]-s.V[s.F[:,0]]); N=np.zeros_like(s.V)
        for i in range(3): np.add.at(N,s.F[:,i],n)
        return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
    def clean(s):
        used=np.unique(s.F); m=-np.ones(len(s.V),int); m[used]=np.arange(len(used)); return Mesh(s.V[used],m[s.F],**{k:v[used] for k,v in s.a.items()})
    def keep(s,mask): return Mesh(s.V,s.F[mask],**s.a).clean()
    def edges(s):
        E=np.sort(np.concatenate([s.F[:,[0,1]],s.F[:,[1,2]],s.F[:,[2,0]]]),1); return np.unique(E,axis=0,return_counts=True)
    def matrix(s):
        E,_=s.edges(); n=len(s.V); A=coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n)).tocsr(); A=A+A.T; return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    def border(s):
        E,c=s.edges(); m=np.zeros(len(s.V),bool); m[E[c==1].ravel()]=True; return m
    def smooth(s,times,part=.5,hold=None):
        A=s.matrix(); V=s.V.copy()
        for _ in range(times):
            N=V+(A@V-V)*part
            if hold is not None: N[hold]=V[hold]
            V=N
        return Mesh(V,s.F,**s.a)
def cut(m,f):
    """Keeps the part where f>0, with a clean edge."""
    f=np.asarray(f,float).copy(); f[np.abs(f)<1e-7]=1e-7; V=[m.V]; A={k:[v] for k,v in m.a.items()}; n=len(m.V); new={}; F=[]
    def mid(i,j):
        nonlocal n
        k=(min(i,j),max(i,j))
        if k not in new:
            t=f[i]/(f[i]-f[j]); new[k]=n; n+=1; V.append((m.V[i]*(1-t)+m.V[j]*t)[None]); [A[q].append((m.a[q][i]*(1-t)+m.a[q][j]*t)[None]) for q in A]
        return new[k]
    pos=f[m.F]>0; c=pos.sum(1); F.append(m.F[c==3])
    extra=[]
    for tri,p in zip(m.F[(c==1)|(c==2)],pos[(c==1)|(c==2)]):
        i=int(np.argmax(p)) if p.sum()==1 else int(np.argmin(p)); a,b,d=tri[i],tri[(i+1)%3],tri[(i+2)%3]
        ab,ad=mid(a,b),mid(a,d)
        if p.sum()==1: extra.append([a,ab,ad])
        else: extra+= [[ab,b,d],[ab,d,ad]]
    F.append(np.array(extra,int).reshape(-1,3)); r=Mesh(np.concatenate(V),np.concatenate(F),**{k:np.concatenate(v) for k,v in A.items()}).clean()
    return weld(r,1e-5)
def weld(m,d=1e-5):
    t=cKDTree(m.V); p=t.query_pairs(d,output_type='ndarray'); par=np.arange(len(m.V))
    for a,b in p:
        while par[a]!=a: a=par[a]
        while par[b]!=b: b=par[b]
        par[max(a,b)]=min(a,b)
    for i in range(len(par)):
        r=i
        while par[r]!=r: r=par[r]
        par[i]=r
    F=par[m.F]; ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0]); return Mesh(m.V,F[ok],**m.a).clean()
def divide(m,times=1):
    for _ in range(times):
        F=m.F; E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); U,inv=np.unique(E,axis=0,return_inverse=True); inv=inv.ravel(); n=len(m.V); k=len(F); a,b,c=inv[:k]+n,inv[k:2*k]+n,inv[2*k:]+n
        V=np.concatenate([m.V,(m.V[U[:,0]]+m.V[U[:,1]])/2]); A={q:np.concatenate([v,(v[U[:,0]]+v[U[:,1]])/2]) for q,v in m.a.items()}
        m=Mesh(V,np.concatenate([np.stack([F[:,0],a,c],1),np.stack([a,F[:,1],b],1),np.stack([c,b,F[:,2]],1),np.stack([a,b,c],1)]),**A)
    return m
def skin(spec,detail=1):
    """The surface of the posed body, with the values that the cuts need."""
    V0=body.shape(spec); V,J=body.pose(V0,spec); B=body.base(); keep=B[4]==B[5].index('body'); Q=B[2][keep]
    names,W,_=body.weights(); G=body.game_weights()
    arm={s:sum(W[:,names.index(k+s)] for k in ['upperarm_','lowerarm_','hand_']+[f'{f}_0{n}_' for f in ['index','middle','ring','pinky','thumb'] for n in '123']) for s in 'lr'}
    hand=sum(W[:,names.index(k+s)] for s in 'lr' for k in ['hand_']+[f'{f}_0{n}_' for f in ['index','middle','ring','pinky','thumb'] for n in '123'])
    m=Mesh(V,np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]),w=G,arm=np.stack([arm['l'],arm['r']],1),hand=hand,i=np.arange(len(V)),skull=W[:,names.index('head')],uv0=first_uv()).clean(); m.Q=Q; J['V']=V; landmarks(J,V)
    return m,J,V
def first_uv():
    _,UV,F,FT,G,names=body.base(); u=np.zeros((19158,2)); u[F[::-1].ravel()]=UV[FT[::-1].ravel()]; return u
def mask(name):
    from PIL import Image
    return np.asarray(Image.open(body.D+f'textures/mpfb_{name}.jpg').convert('L'),float)/255
def sample(img,uv):
    h,w=img.shape[:2]; x=np.clip(uv[:,0]*w-.5,0,w-1.001); y=np.clip((1-uv[:,1])*h-.5,0,h-1.001); i=x.astype(int); j=y.astype(int); a=x-i; b=y-j
    if img.ndim==3: a=a[:,None]; b=b[:,None]
    i2=np.minimum(i+1,w-1); j2=np.minimum(j+1,h-1); return (img[j,i]*(1-a)+img[j,i2]*a)*(1-b)+(img[j2,i]*(1-a)+img[j2,i2]*a)*b
def landmarks(J,V):
    u=first_uv()[:13380]; l=V[:13380][sample(mask('lips'),u)>.5]; front=l[l[:,2]>l[:,2].max()-.045]; mid=front[np.abs(front[:,0])<.008]
    up=mid[:,1].max(); lo=mid[:,1].min(); J['lips']=dict(x=np.abs(front[:,0]).max(),y=(up+lo)/2,top=up,bottom=lo,z=front[:,2].max(),ear=0); ears=V[:13380][(np.abs(V[:13380,0])>np.abs(V[:13380,0][np.abs(V[:13380,1]-J['lips']['y']-.06)<.03]).max()*.0+.108)&(V[:13380,1]>J['head'][1])&(np.abs(V[:13380,0])<.14)]; J['lips']['ear']=ears[:,2].mean() if len(ears) else 0
    for s in 'lr': e=V[body.members(f'helper-{s}-eye')]; c=(e.max(0)+e.min(0))/2; J['eye_'+s]=(c,np.linalg.norm(e-c,axis=1).mean())
    t=V[:13380]; n=t[(np.abs(t[:,0])<.01)&(np.abs(t[:,1]-J['lips']['top']-.03)<.03)]; J['nose']=n[n[:,2].argmax()]
def along(P,J,side):
    """How far along the arm, and how far from its middle line."""
    S,E,W=J[side][:3]; d=(W-S)/np.linalg.norm(W-S); t=(P-S)@d; return t,np.linalg.norm(P-S-np.outer(t,d),axis=1)
def push_out(P,tree_mesh,ease):
    """Moves points that are too close to the body away from it."""
    from mathutils.bvhtree import BVHTree
    bv=BVHTree.FromPolygons(tree_mesh.V.tolist(),tree_mesh.F.tolist()); N=tree_mesh.normals(); out=P.copy(); ease=np.broadcast_to(ease,len(P))
    for i,p in enumerate(P):
        q,n,f,d=bv.find_nearest(p.tolist())
        q=np.array(q); n=N[tree_mesh.F[f]].mean(0); h=(p-q)@n
        if h<ease[i]: out[i]=p+n*(ease[i]-h)
    return out
def to_blender(name,m):
    me=bpy.data.meshes.new(name); me.from_pydata(np.stack([m.V[:,0],-m.V[:,2],m.V[:,1]],1).tolist(),[],m.F.tolist()); me.update(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def drape(m,solid,pins,frames=45,grow=.0,stiff=15,bend=.6,mass=.3,air=1.0,thick=.006,gravity=1.0,self_hit=False,pressure=0,friction=5,quality=7):
    """pins: 0..1 for every point, 1 stays where it is."""
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.frame_start=1; s.frame_end=frames; s.gravity=(0,0,-9.8*gravity)
    b=to_blender('solid',solid); b.modifiers.new('hit','COLLISION'); b.collision.thickness_outer=thick; b.collision.cloth_friction=friction
    o=to_blender('cloth',m); g=o.vertex_groups.new(name='pin')
    for i in np.nonzero(pins>0)[0]: g.add([int(i)],float(pins[i]),'REPLACE')
    c=o.modifiers.new('cloth','CLOTH'); t=c.settings; t.quality=quality; t.mass=mass; t.tension_stiffness=t.compression_stiffness=stiff; t.shear_stiffness=stiff*.6; t.bending_stiffness=bend; t.air_damping=air; t.tension_damping=t.compression_damping=8
    t.vertex_group_mass='pin'; t.pin_stiffness=1; t.shrink_min=-grow
    if pressure: t.use_pressure=True; t.uniform_pressure_force=pressure
    c.collision_settings.distance_min=thick*.5; c.collision_settings.collision_quality=3; c.collision_settings.use_self_collision=self_hit; c.collision_settings.self_distance_min=thick*.8
    c.point_cache.frame_end=frames
    for f in range(1,frames+1): s.frame_set(f)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); n=len(m.V); co=np.empty(n*3); e.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    return Mesh(np.stack([co[:,0],co[:,2],-co[:,1]],1),m.F,**m.a)

def soften(m,f,times):
    A=m.matrix(); f=np.asarray(f,float)
    for _ in range(times): f=(f+A@f)/2
    return f
