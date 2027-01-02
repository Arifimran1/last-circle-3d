"""A photo studio: dense meshes with a colour at every point, real skin, real strands of hair, soft boxes."""
import bpy, numpy as np, math, body
S2=lambda a: np.stack([a[...,0],-a[...,2],a[...,1]],-1)      # game -> Blender
lin=lambda c: np.where(np.asarray(c)<=.04045,np.asarray(c)/12.92,((np.clip(c,0,None)+.055)/1.055)**2.4)
def reset(size=(900,1200),samples=64,bg=(.012,.013,.016)):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=samples; s.cycles.use_denoising=True; s.cycles.max_bounces=6; s.cycles.transparent_max_bounces=12; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.03
    s.render.resolution_x,s.render.resolution_y=size; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.render.image_settings.file_format='PNG'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(*bg,1); w.node_tree.nodes['Background'].inputs[1].default_value=1; return s
def light(at,to,size,watt,color=(1,1,1),shape=None):
    l=bpy.data.lights.new('l','AREA'); l.energy=watt; l.color=color; l.size=size if np.isscalar(size) else size[0]
    if not np.isscalar(size): l.shape='RECTANGLE'; l.size_y=size[1]
    o=bpy.data.objects.new('l',l); bpy.context.scene.collection.objects.link(o); aim(o,at,to); return o
def aim(o,at,to):
    a=S2(np.array(at,float)); t=S2(np.array(to,float)); d=t-a; o.location=a; o.rotation_euler=(math.atan2(math.hypot(d[0],d[1]),-d[2]),0,math.atan2(d[1],d[0])-math.pi/2)
def camera(at,to,lens=85,focus=None,fstop=4):
    c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera=c; c.data.lens=lens; aim(c,at,to)
    if focus is not None: c.data.dof.use_dof=True; c.data.dof.focus_distance=focus; c.data.dof.aperture_fstop=fstop
def shoot(path): bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
def add_mesh(name,V,F,mat,color=None,rough=None,smooth=True,extra={}):
    F=np.asarray(F); m=bpy.data.meshes.new(name); n=F.shape[1]; m.vertices.add(len(V)); m.vertices.foreach_set('co',S2(V).astype(np.float32).ravel()); m.loops.add(F.size); m.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start',np.arange(0,F.size,n,dtype=np.int32)); m.update(calc_edges=True)
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    if color is not None: a=m.attributes.new('tint','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.concatenate([lin(np.clip(color,0,1)),np.ones((len(V),1))],1).astype(np.float32).ravel())
    if rough is not None: a=m.attributes.new('rough','FLOAT','POINT'); a.data.foreach_set('value',np.asarray(rough,np.float32).ravel())
    for k,v in extra.items(): a=m.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(v,np.float32).ravel())
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); m.materials.append(mat); return o
def material(name,base=(.5,.5,.5),rough=.5,metal=0,sss=0,sss_scale=.02,coat=0,coat_rough=.1,sheen=0,bump=None,bump2=None,spec=.5,use_tint=False,use_rough=False,aniso=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; I=b.inputs; I['Base Color'].default_value=(*lin(base),1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Specular IOR Level'].default_value=spec
    if sss: I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=(1,.32,.16); I['Subsurface Scale'].default_value=sss_scale
    if coat: I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=coat_rough
    if sheen: I['Sheen Weight'].default_value=sheen; I['Sheen Roughness'].default_value=.4
    if aniso: I['Anisotropic'].default_value=aniso
    def attr(n): a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name=n; return a
    if use_tint: nt.links.new(attr('tint').outputs['Color'],I['Base Color'])
    if use_rough: nt.links.new(attr('rough').outputs['Fac'],I['Roughness'])
    last=None
    for q in (bump,bump2):
        if not q: continue
        kind,scale,strength,dist=q; co=nt.nodes.new('ShaderNodeTexCoord')
        if kind=='noise': t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=6; h=t.outputs['Fac']
        elif kind=='cells': t=nt.nodes.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value=scale; t.feature='SMOOTH_F1'; h=t.outputs['Distance']
        elif kind=='weave': t=nt.nodes.new('ShaderNodeTexWave'); t.inputs['Scale'].default_value=scale; t.inputs['Distortion'].default_value=.6; t.bands_direction='DIAGONAL'; h=t.outputs['Fac']
        nt.links.new(co.outputs['Object'],t.inputs['Vector']); bn=nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value=strength; bn.inputs['Distance'].default_value=dist; nt.links.new(h,bn.inputs['Height'])
        if last: nt.links.new(last.outputs['Normal'],bn.inputs['Normal'])
        last=bn
    if last: nt.links.new(last.outputs['Normal'],I['Normal'])
    return m
def subsurf(V,Q,level,attrs={}):
    """Smooths a mesh of quads like film studios do, and carries values along."""
    m=bpy.data.meshes.new('q'); m.from_pydata(V.tolist(),[],[list(dict.fromkeys(map(int,f))) for f in Q]); m.update(); keys=[]
    for k,v in attrs.items():
        v=np.asarray(v,np.float32); v=v[:,None] if v.ndim==1 else v
        for i in range(v.shape[1]): a=m.attributes.new(f'{k}__{i}','FLOAT','POINT'); a.data.foreach_set('value',v[:,i])
    o=bpy.data.objects.new('q',m); bpy.context.scene.collection.objects.link(o); d=o.modifiers.new('s','SUBSURF'); d.levels=d.render_levels=level; e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n=len(e.vertices); co=np.empty(n*3,np.float32); e.vertices.foreach_get('co',co); L=np.empty(len(e.loops),np.int32); e.loops.foreach_get('vertex_index',L); out={}
    for k,v in attrs.items():
        v=np.asarray(v); w=1 if v.ndim==1 else v.shape[1]; c=[]
        for i in range(w): q=np.empty(n,np.float32); e.attributes[f'{k}__{i}'].data.foreach_get('value',q); c.append(q)
        out[k]=np.stack(c,1) if v.ndim>1 else c[0]
    bpy.data.objects.remove(o); return co.reshape(-1,3).astype(float),L.reshape(-1,4),out
def strands(name,P,r0,mat,tip=.25):
    """P: strands x points x 3."""
    n,k=P.shape[:2]; h=bpy.data.hair_curves.new(name); h.add_curves([k]*n); h.attributes['position'].data.foreach_set('vector',S2(P).astype(np.float32).ravel()); a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT'); t=np.linspace(0,1,k); a.data.foreach_set('value',(np.broadcast_to(r0,(n,))[:,None]*(1-(1-tip)*t**2)[None]).astype(np.float32).ravel()); o=bpy.data.objects.new(name,h); bpy.context.scene.collection.objects.link(o); h.materials.append(mat); return o
def hair_material(color,rough=.28,rand=.12,coat=0.0):
    m=bpy.data.materials.new('hair'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); b.parametrization='COLOR'; b.inputs['Color'].default_value=(*lin(color),1); b.inputs['Roughness'].default_value=rough; b.inputs['Radial Roughness'].default_value=.35; b.inputs['Random Roughness'].default_value=.3
    i=nt.nodes.new('ShaderNodeHairInfo'); h=nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Color'].default_value=(*lin(color),1); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=1-rand*3; mr.inputs['To Max'].default_value=1+rand*3; nt.links.new(i.outputs['Random'],mr.inputs['Value']); nt.links.new(mr.outputs[0],h.inputs['Value']); nt.links.new(h.outputs[0],b.inputs['Color']); nt.links.new(b.outputs[0],o.inputs['Surface']); return m

def red_hair(melanin=.50,red=.92,rough=.30):
    """Natural copper hair: the colour comes from the same pigments as in real hair."""
    m=hair_material((.3,.1,.05),rough); nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_HAIR_PRINCIPLED'][0]; [nt.links.remove(l) for l in list(b.inputs['Color'].links)]; b.parametrization='MELANIN'; b.inputs['Melanin'].default_value=melanin; b.inputs['Melanin Redness'].default_value=red; b.inputs['Random Color'].default_value=.35; i=[n for n in nt.nodes if n.type=='HAIR_INFO'][0]; nt.links.new(i.outputs['Random'],b.inputs['Random']); return m
