"""Pictures with Blender, to look at a shape before it goes into the game."""
import bpy, numpy as np, math
def scene(size=(700,1000),samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.samples=samples; s.cycles.use_denoising=True; s.cycles.device='CPU'
    s.render.resolution_x,s.render.resolution_y=size; s.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.5,.58,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
    for loc,e,sz in (((2.5,-3.5,4.5),260,2),((-3.5,-2,2.5),90,3),((0,4,3.5),160,2)):
        l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=sz; o=bpy.data.objects.new('l',l); o.location=loc; s.collection.objects.link(o)
        d=-np.array(loc)+np.array([0,0,1.3]); o.rotation_euler=(math.atan2(math.hypot(d[0],d[1]),-d[2]),0,math.atan2(d[1],d[0])-math.pi/2)
    return s
def mesh(name,V,F,color=(.6,.42,.32),rough=.5,smooth=True,mat=None):
    m=bpy.data.meshes.new(name); P=np.stack([V[:,0],-V[:,2],V[:,1]],1); m.from_pydata(P.tolist(),[],[list(dict.fromkeys(map(int,f))) for f in F]); m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o)
    if mat is None:
        mat=bpy.data.materials.new(name); mat.use_nodes=True; b=mat.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    m.materials.append(mat); return o
def shoot(path,eye,to,lens=50):
    s=bpy.context.scene; c=s.camera
    if not c: c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera=c
    c.data.lens=lens; e=np.array([eye[0],-eye[2],eye[1]]); t=np.array([to[0],-to[2],to[1]]); c.location=e; d=t-e
    c.rotation_euler=(math.atan2(math.hypot(d[0],d[1]),-d[2]),0,math.atan2(d[1],d[0])-math.pi/2)
    s.render.filepath=path; bpy.ops.render.render(write_still=True)
