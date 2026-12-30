import sys;sys.path.insert(0,'.')
from lib import *;T=ROOT+'/tex/';STAGE=sys.argv[-1]
if STAGE=='bake':
    reset();a=np.load(ROOT+'/blender/fig1.npz');WR=os.path.exists(ROOT+'/blender/fig2.npz');b=np.load(ROOT+('/blender/fig2.npz' if WR else '/blender/fig2_none.npz'))
    # atlas: shroud u 0..1 (2.1 m), v 0..0.64 ; wrap v 0.66..1
    nu,nv=int(a['nu']),int(a['nv']);F=a['F'];q=F[:nu*(nv-1)]
    v=a['v1'];n0=len(q);cap=F[n0:]
    uv=[]
    for f in F:
        if len(uv)<n0*4:
            i=len(uv)//4;c=i%nu;r=i//nu
            uv+= [(c/nu,.495-.49*r/(nv-1)),(c/nu,.495-.49*(r+1)/(nv-1)),((c+1)/nu,.495-.49*(r+1)/(nv-1)),((c+1)/nu,.495-.49*r/(nv-1))]
        else: uv+=[(.5+(v[k,0])*.05,.497+(v[k,1]+.05)*.02) for k in f]
    vs=smoothv(v,q,14,.5);hw=np.clip((v[:,2:3]-1.36)/.10,0,1);vs[:nu]=v[:nu];v=v*(1-hw)+vs*hw;sh=mesh('shroud',v,F,uv)   # the veil inside the hood stays plain
    mu,mv=int(b['mu']),int(b['mv']);g=np.stack(np.meshgrid(np.linspace(0,1,mu),np.linspace(.997,.505,mv),indexing='ij'),-1).reshape(-1,2);wr=mesh('wrap',b['v'],b['F'],g)
    for o in(sh,wr):
        import bmesh;bm=bmesh.new();bm.from_mesh(o.data);
        nrm=sum((f.normal.dot(f.calc_center_median()-__import__('mathutils').Vector((0,-.03,f.calc_center_median().z)))*f.calc_area() for f in bm.faces));
        if nrm<0: [f.normal_flip() for f in bm.faces]
        bm.to_mesh(o.data);bm.free();o.data.shade_smooth()
    his=[subdiv(sh,2,'sh_hi'),subdiv(wr,2,'wr_hi')]
    # drop shroud faces that the wrap hides completely
    lows=[decimate(subdiv(sh,0,'sh_lo'),19500),decimate(subdiv(wr,0,'wr_lo'),17500)]
    sh.hide_render=wr.hide_render=True
    active(lows[0]);lows[1].select_set(True);bpy.ops.object.join();low=bpy.context.object;low.name='figure'
    z=co(low)[:,2].min();print('floor',z,'height',co(low)[:,2].max(),'tris',tris(low))
    bake(low,his,'NORMAL',2048,T+'figure_nraw.png',.008,4)
    for h in his: h.hide_render=True
    gr=mesh('g',[(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[(0,1,2,3)])
    bake(low,[],'AO',1024,T+'figure_aoraw.png',samples=48,dist=.45)
    # height map for the damp hem
    m=bpy.data.materials.new('p');m.use_nodes=True;t=m.node_tree;ge=t.nodes.new('ShaderNodeNewGeometry');se=t.nodes.new('ShaderNodeSeparateXYZ');em=t.nodes.new('ShaderNodeEmission');t.links.new(ge.outputs['Position'],se.inputs[0]);t.links.new(se.outputs[2],em.inputs[0]);t.links.new(em.outputs[0],t.nodes['Material Output'].inputs[0])
    i=bpy.data.images.new('pos',1024,1024);i.colorspace_settings.name='Non-Color';n=t.nodes.new('ShaderNodeTexImage');n.image=i;t.nodes.active=n;low.data.materials.append(m);cycles(1);active(low);bpy.ops.object.bake(type='EMIT');i.filepath_raw=T+'figure_pos.png';i.file_format='PNG';i.save();low.data.materials.clear()
    for o in his+[sh,wr,gr]: bpy.data.objects.remove(o)
    save('fig3')
else:
    bpy.ops.wm.open_mainfile(filepath=ROOT+'/blender/fig3.blend');low=bpy.data.objects['figure'];low.data.materials.clear()
    low.data.materials.append(pbr('white_linen',T+'figure_bc.jpg',T+'figure_nor.jpg',orm=T+'figure_orm.jpg',double=True));save('figure_final');glb(ROOT+'/out/figure.glb',[low],big=('figure_nor','figure_bc'))
