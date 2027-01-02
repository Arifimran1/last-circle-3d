"""Takes a picture of the saved studio. python3 snap.py body|face width height samples name"""
import bpy, sys, numpy as np, studio as st, time
what,w,h,n,name=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
bpy.ops.wm.open_mainfile(filepath='/home/claude/hero/out/pilot%s.blend'%('_face' if what=='face' else '')); hx=np.load('/home/claude/hero/out/hx.npy'); s=bpy.context.scene; s.render.resolution_x,s.render.resolution_y=w,h; s.cycles.samples=n; s.cycles.device='CPU'; t=time.time()
if len(sys.argv)>6: exec(open(sys.argv[6]).read())
VIEW=dict(body=((.20,.86,8.3),(.215,1.285,0),92),face=((.34,2.20,3.2),(hx[0]+.030,hx[1]+.000,0),165),half=((.30,1.75,4.2),(.14,1.94,0),85),back=((-3.4,1.6,-6.6),(.1,1.2,0),80))
e,to,l=VIEW[what]; st.camera(e,to,l); st.shoot('/home/claude/hero/out/'+name); print(name,round(time.time()-t),'s')
