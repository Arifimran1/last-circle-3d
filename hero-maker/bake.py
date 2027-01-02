"""Makes one light model and its pictures from the detailed parts."""
import simp, numpy as np, xatlas, meshoptimizer as mo, trimesh, json, time
from numba import njit
from parts import *
SIZE=2048
@njit(cache=True)
def raster(uv,F,n,tid,bary):
    for f in range(len(F)):
        a,b,c=uv[F[f,0]],uv[F[f,1]],uv[F[f,2]]; x0=max(0,int(min(a[0],b[0],c[0])-2)); x1=min(n-1,int(max(a[0],b[0],c[0])+2)); y0=max(0,int(min(a[1],b[1],c[1])-2)); y1=min(n-1,int(max(a[1],b[1],c[1])+2)); den=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(den)<1e-12: continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px=x+.5;py=y+.5; w1=((px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1]))/den; w2=((b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]))/den; w0=1-w1-w2
                if w0>=-1e-4 and w1>=-1e-4 and w2>=-1e-4: tid[y,x]=f; bary[y,x,0]=w0; bary[y,x,1]=w1; bary[y,x,2]=w2
@njit(cache=True)
def spread(img,have,times):
    """Fills the gaps between the pieces, so no wrong colour shows at the seams."""
    h,w,c=img.shape
    for _ in range(times):
        new=have.copy(); add=img.copy()
        for y in range(h):
            for x in range(w):
                if have[y,x]: continue
                n=0; s=np.zeros(c)
                for dy in (-1,0,1):
                    for dx in (-1,0,1):
                        yy=y+dy; xx=x+dx
                        if 0<=yy<h and 0<=xx<w and have[yy,xx]: s+=img[yy,xx]; n+=1
                if n: add[y,x]=s/n; new[y,x]=True
        img[:]=add; have[:]=new
ctx_normal=1.6
def simplify(m,err,lock=False,ratio=0.0):
    N=m.normals(); m=Mesh(m.V,m.F,**m.a,hn0=N) if 'hn0' not in m.a else m; W=m.a.get('w'); at=np.concatenate([N*ctx_normal]+([W[:,np.argsort(-W.sum(0))[:10]]*.5] if W is not None else []),1); return Mesh(m.V,simp.simplify(m.F,m.V,at,np.full(at.shape[1],.006),max(12,int(m.F.size*ratio)),err,mo.SIMPLIFY_ERROR_ABSOLUTE|(mo.SIMPLIFY_LOCK_BORDER if lock else 0)),**m.a).clean()
def build(parts,detail,out,shade_fn,ctx,err=.0018,cards=()):
    """parts: name -> Mesh. detail: name -> how much room it gets in the picture. cards: names that use the shared strand picture."""
    t0=time.time(); baked=[n for n in parts if n not in cards]; low={}; 
    for n in baked:
        m=parts[n]; e=err*(ctx['err'].get(n,1))
        if 'inner' in m.a:
            half=len(m.V)//2; outer=Mesh(m.V[:half],m.F[(m.F<half).all(1)],hn0=m.normals()[:half],**{k:v[:half] for k,v in m.a.items() if k!='inner'}); thick=np.median(np.linalg.norm(m.V[half:]-m.V[:half],axis=1)); lo=simplify(outer,e); low[n]=thicken(lo,thick); q=len(lo.V); low[n].a['hn0'][q:]*=-1
        else: low[n]=simplify(m,e)
    print('triangles',{n:len(m.F) for n,m in low.items()},sum(len(m.F) for m in low.values()))
    # Unwrap. Inner sides of cloth and other hidden things get less room.
    V=[];F=[];P=[];n0=0; names=[]; scale=[]
    atlas=xatlas.Atlas(); 
    for i,n in enumerate(baked):
        m=low[n]; k=detail.get(n,1.0); q=m.V*k
        if 'inner' in m.a:
            inn=m.a['inner'][m.F][:,:,0].min(1)>.5; a=m.keep(~inn); b=m.keep(inn); low[n]=m=join2(a,b); q=m.V.copy()*k; q[len(a.V):]=b.V*k*.45
        atlas.add_mesh(q.astype(np.float32),m.F.astype(np.uint32),m.normals().astype(np.float32))
    tile=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],np.float32)*[ctx['tile'][0],ctx['tile'][1],0]; atlas.add_mesh(tile.astype(np.float32),np.array([[0,1,2],[0,2,3]],np.uint32))
    co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.2; co.max_cost=3.0; po=xatlas.PackOptions(); po.padding=5; po.resolution=SIZE; po.bilinear=True; po.rotate_charts=True; po.blockAlign=True
    # Look for the largest scale that fits into one square.
    lo,hi=None,None; tpu=ctx.get('tpu',520.)
    atlas.generate(co,po); 
    for _ in range(9):
        po.texels_per_unit=tpu; po.resolution=0; atlas.generate(co,po); w=max(atlas.width,atlas.height)
        if w<=SIZE: lo=tpu; tpu=tpu*1.12 if hi is None else (lo+hi)/2
        else: hi=tpu; tpu=tpu/1.12 if lo is None else (lo+hi)/2
        if lo and hi and hi/lo<1.012: break
    po.texels_per_unit=lo; atlas.generate(co,po); print('texels per unit',round(lo),atlas.width,atlas.height,'used',round(atlas.utilization,2) if not hasattr(atlas.utilization,'__len__') else atlas.utilization)
    Vs=[];UV=[];Fs=[];A={k:[] for k in('w','k','inner')}; part=[]; own=[]; off=0
    for i,n in enumerate(baked):
        m=low[n]; vm,idx,uv=atlas.get_mesh(i); uv=uv*[atlas.width,atlas.height]; Vs.append(m.V[vm]); UV.append(uv); Fs.append(idx.astype(int)+off); A['w'].append(m.a['w'][vm]); A['k'].append(m.a['k'][vm]); A['inner'].append(m.a['inner'][vm] if 'inner' in m.a else np.zeros((len(vm),1))); part.append(np.full(len(idx),i)); own.append(m.a['hn0'][vm]); off+=len(vm)
    vm,idx,tuv=atlas.get_mesh(len(baked)); tuv=tuv*[atlas.width,atlas.height]; T=np.zeros((4,2)); T[vm]=tuv
    V=np.concatenate(Vs); UV=np.concatenate(UV); F=np.concatenate(Fs); part=np.concatenate(part); q0=UV[F[:,1]]-UV[F[:,0]]; q1=UV[F[:,2]]-UV[F[:,0]]; real=np.abs(q0[:,0]*q1[:,1]-q1[:,0]*q0[:,1])>1e-9; F=F[real]; part=part[real]; N=np.concatenate(own); A={k:np.concatenate(v) for k,v in A.items()}
    if (UV.max()>SIZE): raise SystemExit('does not fit')
    tid=-np.ones((SIZE,SIZE),np.int32); ba=np.zeros((SIZE,SIZE,3),np.float32); raster(UV.astype(np.float64),F,SIZE,tid,ba); ys,xs=np.nonzero(tid>=0); t=tid[ys,xs]; b=np.clip(ba[ys,xs],0,1); b/=b.sum(1,keepdims=True); tri=F[t]; n_tex=len(t); print('texels',n_tex,round(time.time()-t0,1),'s')
    pos=(V[tri]*b[:,:,None]).sum(1); nor=(N[tri]*b[:,:,None]).sum(1); nor/=np.linalg.norm(nor,axis=1,keepdims=True)
    # Directions of the picture on the surface.
    e1=V[F[:,1]]-V[F[:,0]]; e2=V[F[:,2]]-V[F[:,0]]; d1=UV[F[:,1]]-UV[F[:,0]]; d2=UV[F[:,2]]-UV[F[:,0]]; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-9,1e-9,det); dPu=(e1*d2[:,1:2]-e2*d1[:,1:2])/det[:,None]; dPv=(e2*d1[:,0:1]-e1*d2[:,0:1])/det[:,None]; dPu=dPu[t]; dPv=dPv[t]; su=np.linalg.norm(dPu,axis=1); sv=np.linalg.norm(dPv,axis=1); Tu=dPu/su[:,None]; Tv=dPv/sv[:,None]
    # The same spot on the detailed part.
    hiN=np.zeros_like(pos); hiP=np.zeros_like(pos); at={}; keys=ctx['keys']; 
    for k,w in keys.items(): at[k]=np.zeros((n_tex,w),np.float32)
    pid=part[t]
    for i,n in enumerate(baked):
        sel=np.nonzero(pid==i)[0]; m=parts[n]
        if not len(sel): continue
        I=trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.Trimesh(m.V,m.F,process=False)); reach=ctx.get('reach',.012); NN=m.normals(); best=-np.ones(len(sel),int); dist=np.full(len(sel),9.); loc=pos[sel].copy()
        for sgn in (1,-1):
            o=pos[sel]-nor[sel]*1e-5*sgn*0; tri_,ray_,l=I.intersects_id(o+nor[sel]*reach*sgn*0.0-nor[sel]*sgn*1e-6*-1,nor[sel]*sgn,multiple_hits=False,return_locations=True)
            d=np.linalg.norm(l-o[ray_],axis=1); fn=np.cross(m.V[m.F[tri_,1]]-m.V[m.F[tri_,0]],m.V[m.F[tri_,2]]-m.V[m.F[tri_,0]]); ok=(d<reach)&(d<dist[ray_])&((fn*nor[sel][ray_]).sum(1)>0); best[ray_[ok]]=tri_[ok]; dist[ray_[ok]]=d[ok]; loc[ray_[ok]]=l[ok]
        miss=best<0
        if miss.any():
            bv=BVHTree.FromPolygons(m.V.tolist(),m.F.tolist())
            for j in np.nonzero(miss)[0]:
                q,_,f,_=bv.find_nearest(pos[sel[j]].tolist()); best[j]=f; loc[j]=q
        T3=m.V[m.F[best]]; v0=T3[:,1]-T3[:,0]; v1=T3[:,2]-T3[:,0]; v2=loc-T3[:,0]; d00=(v0*v0).sum(1); d01=(v0*v1).sum(1); d11=(v1*v1).sum(1); d20=(v2*v0).sum(1); d21=(v2*v1).sum(1); dn=np.maximum(d00*d11-d01*d01,1e-18); bb=(d11*d20-d01*d21)/dn; cc=(d00*d21-d01*d20)/dn; w3=np.clip(np.stack([1-bb-cc,bb,cc],1),0,1); w3/=w3.sum(1,keepdims=True)
        q=m.F[best]; hn=(NN[q]*w3[:,:,None]).sum(1); hiN[sel]=hn/np.maximum(np.linalg.norm(hn,axis=1,keepdims=True),1e-9); hiP[sel]=loc
        for k in keys:
            if k in m.a: a=m.a[k]; a=a[:,None] if a.ndim==1 else a; at[k][sel]=(a[q]*w3[:,:,None]).sum(1)[:,:keys[k]]
    print('spots found',round(time.time()-t0,1),'s')
    # How much light reaches every spot.
    allm=join(*[Mesh(m.V,m.F,w=np.zeros((len(m.V),1))) for n,m in parts.items() if n not in cards and n not in ctx.get('no_shadow',())]); I=trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.Trimesh(allm.V,allm.F,process=False)); rng=np.random.default_rng(3); occ=np.zeros(n_tex,np.float32); rays=ctx.get('rays',28); step=max(1,ctx.get('ao_step',2)); pick=np.nonzero((xs%step==0)&(ys%step==0))[0]; n_=hiN[pick]; o=hiP[pick]+nor[pick]*.0035; a_=np.where(np.abs(n_[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); tx=np.cross(a_,n_); tx/=np.linalg.norm(tx,axis=1,keepdims=True); ty=np.cross(n_,tx); acc=np.zeros(len(pick))
    for r in range(rays):
        u=(r+rng.random(len(pick)))/rays; ph=rng.random(len(pick))*6.2832; s=np.sqrt(u); d=tx*(s*np.cos(ph))[:,None]+ty*(s*np.sin(ph))[:,None]+n_*np.sqrt(1-u)[:,None]; tri_,ray_,l=I.intersects_id(o,d,multiple_hits=False,return_locations=True); ds=np.linalg.norm(l-o[ray_],axis=1); np.add.at(acc,ray_,np.clip(1-ds/.32,0,1)**.8)
    small=np.full((SIZE,SIZE,1),0.); hv=np.zeros((SIZE,SIZE),np.bool_); small[ys[pick],xs[pick],0]=1-acc/rays; hv[ys[pick],xs[pick]]=True; small=small[::step,::step].copy(); hv=hv[::step,::step].copy(); spread(small,hv,4); from scipy.ndimage import gaussian_filter
    wgt=gaussian_filter(hv.astype(float),.8); sm=gaussian_filter(small[...,0]*hv,.8)/np.maximum(wgt,1e-6); ao=sm[np.minimum(ys//step,sm.shape[0]-1),np.minimum(xs//step,sm.shape[1]-1)]
    print('light',round(time.time()-t0,1),'s')
    kid=np.round(at['k'][:,0]).astype(int); col,rough,metal,high,alpha=shade_fn(dict(P=hiP,N=hiN,ao=ao,k=kid,part=pid,names=baked,inner=at['inner'][:,0]>.5,**{k:v for k,v in at.items() if k not in('k','inner')}),ctx)
    # Small height differences become directions.
    H=np.full((SIZE,SIZE),np.nan); H[ys,xs]=high
    def diff(dx,dy):
        q=np.full(n_tex,0.); a=H[np.minimum(ys+dy,SIZE-1),np.minimum(xs+dx,SIZE-1)]; c=H[np.maximum(ys-dy,0),np.maximum(xs-dx,0)]; sa=tid[np.minimum(ys+dy,SIZE-1),np.minimum(xs+dx,SIZE-1)]; sc=tid[np.maximum(ys-dy,0),np.maximum(xs-dx,0)]; oa=(sa>=0)&(part[np.maximum(sa,0)]==pid); oc=(sc>=0)&(part[np.maximum(sc,0)]==pid); both=oa&oc; q[both]=(a[both]-c[both])/2; return np.where(np.isfinite(q),q,0)
    gu=diff(1,0)/su; gv=diff(0,1)/sv; Tu2=Tu-nor*(Tu*nor).sum(1,keepdims=True); Tu2/=np.maximum(np.linalg.norm(Tu2,axis=1,keepdims=True),1e-9); Tv2=Tv-nor*(Tv*nor).sum(1,keepdims=True); Tv2/=np.maximum(np.linalg.norm(Tv2,axis=1,keepdims=True),1e-9)
    bent=hiN-Tu2*np.clip(gu,-1.2,1.2)[:,None]-Tv2*np.clip(gv,-1.2,1.2)[:,None]; bent/=np.linalg.norm(bent,axis=1,keepdims=True); G=np.stack([(Tu2*Tu2).sum(1),(Tu2*Tv2).sum(1),(Tv2*Tv2).sum(1)],1); bu=(bent*Tu2).sum(1); bv_=(bent*Tv2).sum(1); dd=np.maximum(G[:,0]*G[:,2]-G[:,1]**2,1e-3); nx=(bu*G[:,2]-bv_*G[:,1])/dd; ny=(bv_*G[:,0]-bu*G[:,1])/dd; nz=np.maximum((bent*nor).sum(1),.15); ln=np.sqrt(nx*nx+ny*ny+nz*nz); nt=np.stack([nx,ny,nz],1)/ln[:,None]
    pictures={}
    for name,data,fill in (('color',np.concatenate([col,alpha[:,None]],1),(0,0,0,0)),('normal',nt*.5+.5,(.5,.5,1)),('rest',np.stack([ao,rough,metal],1),(1,.8,0))):
        im=np.zeros((SIZE,SIZE,data.shape[1])); im[:]=fill; im[ys,xs]=data; hv=tid>=0; spread(im,hv.copy(),6); pictures[name]=im
    return dict(V=V,F=F,UV=UV/SIZE,N=N,w=A['w'],k=A['k'],part=part,names=baked,tile=T/SIZE,pictures=pictures,low=low)
def join2(a,b):
    keys=set(a.a)&set(b.a); return Mesh(np.concatenate([a.V,b.V]),np.concatenate([a.F,b.F+len(a.V)]),**{k:np.concatenate([a.a[k],b.a[k]]) for k in keys})
