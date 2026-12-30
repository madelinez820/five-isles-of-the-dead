import bpy, numpy as np, math, os, sys, time
ROOT='..'
V=lambda *a: np.array(a,float)

# ---------- signed distance fields -> mesh ----------
def cone(P,a,b,ra,rb,flat=None):
    """tapered capsule; flat=(axis,scale) squashes distance across an axis"""
    a=np.asarray(a,float);b=np.asarray(b,float)
    if flat is not None:
        ax=np.asarray(flat[0],float);ax/=np.linalg.norm(ax);s=flat[1]
        ab=b-a;t=np.clip(((P-a)@ab)/(ab@ab),0,1)
        d=P-(a+t[...,None]*ab);h=d@ax
        d=d+(h*(1/s-1))[...,None]*ax
        return (np.linalg.norm(d,axis=-1)-(ra+(rb-ra)*t))*min(1,s)**.5
    ab=b-a;t=np.clip(((P-a)@ab)/(ab@ab),0,1)
    return np.linalg.norm(P-(a+t[...,None]*ab),axis=-1)-(ra+(rb-ra)*t)
def ell(P,c,r,R=None):
    d=P-np.asarray(c,float)
    if R is not None: d=d@R
    r=np.asarray(r,float)
    k0=np.linalg.norm(d/r,axis=-1);k1=np.linalg.norm(d/(r*r),axis=-1)
    return k0*(k0-1)/np.maximum(k1,1e-9)
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k
    return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k): return -smin(-a,-b,k)
def grid(lo,hi,h):
    ax=[np.arange(lo[i],hi[i]+h,h,dtype=np.float32) for i in range(3)]
    return np.stack(np.meshgrid(*ax,indexing='ij'),-1)
def surfnet(D,lo,h,iso=0.):
    """surface nets, quads, outward facing for negative-inside"""
    D=np.asarray(D,np.float32)-iso;S=D<0
    n=np.array(D.shape)
    acc=np.zeros((*(n-1),3),np.float32);cnt=np.zeros(n-1,np.int16)
    idx=np.indices(tuple(n-1)).transpose(1,2,3,0)
    def cor(o): return tuple(slice(o[i],n[i]-1+o[i]) for i in range(3))
    for ax in range(3):
        o1,o2=[i for i in range(3) if i!=ax]
        for i in (0,1):
            for j in (0,1):
                c0=[0,0,0];c0[o1]=i;c0[o2]=j;c1=list(c0);c1[ax]=1
                a=D[cor(c0)];b=D[cor(c1)];m=(a<0)!=(b<0)
                t=np.where(m,a/np.where(m,a-b,1),0)
                p=np.zeros((*a.shape,3),np.float32);p[...,o1]=i;p[...,o2]=j;p[...,ax]=t
                acc+=p*m[...,None];cnt+=m
    act=cnt>0;vid=-np.ones(n-1,int);vid[act]=np.arange(act.sum())
    vs=(idx[act]+acc[act]/cnt[act][:,None])*h+np.asarray(lo)
    F=[]
    for ax in range(3):
        o1,o2=(ax+1)%3,(ax+2)%3
        sl0=[slice(None)]*3;sl1=[slice(None)]*3
        sl0[ax]=slice(0,-1);sl1[ax]=slice(1,None)
        for s in (sl0,sl1): s[o1]=slice(1,-1);s[o2]=slice(1,-1)
        a=S[tuple(sl0)];b=S[tuple(sl1)]
        for m,flip in ((a&~b,False),(~a&b,True)):
            c=np.argwhere(m)
            if not len(c): continue
            c[:,o1]+=1;c[:,o2]+=1
            q=[]
            for d1,d2 in((0,0),(-1,0),(-1,-1),(0,-1)):
                k=c.copy();k[:,o1]+=d1;k[:,o2]+=d2
                q.append(vid[k[:,0],k[:,1],k[:,2]])
            q=np.stack(q,1)
            F.append(q[:,::-1] if flip else q)
    return vs,np.concatenate(F)

# ---------- bpy helpers ----------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
def mesh(name,v,f,uv=None,smooth=True,mat=None):
    me=bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v,float).tolist(),[],[list(map(int,x)) for x in f]);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    if smooth: me.shade_smooth()
    if uv is not None: # per-vertex uv or per-loop uv
        l=me.uv_layers.new(name='UVMap');uv=np.asarray(uv,np.float32)
        if len(uv)!=len(me.loops):
            li=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',li);uv=uv[li]
        l.data.foreach_set('uv',uv.ravel())
    if mat: me.materials.append(mat)
    return ob
def co(ob,ev=False):
    if ev:
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
    else: me=ob.data
    a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a)
    if ev: e.to_mesh_clear()
    return a.reshape(-1,3).astype(float)
def setco(ob,v):
    ob.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel());ob.data.update()
def active(ob):
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
def applymods(ob):
    active(ob);e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    ob.modifiers.clear();old=ob.data;ob.data=me;me.name=ob.name;return ob
def decimate(ob,tris):
    n=sum(len(p.vertices)-2 for p in ob.data.polygons)
    if n<=tris: return ob
    m=ob.modifiers.new('d','DECIMATE');m.ratio=tris/n;m.use_collapse_triangulate=True
    return applymods(ob)
def tris(ob): return sum(len(p.vertices)-2 for p in ob.data.polygons)
def collider(ob,thick=.006,fr=20):
    m=ob.modifiers.new('col','COLLISION');s=ob.collision
    s.thickness_outer=thick;s.thickness_inner=.05;s.cloth_friction=fr;s.use_culling=False;return ob
def cloth(ob,mass=.35,tens=25,shear=10,bend=1.2,air=1.5,q=10,cq=4,dist=.006,selfd=.005,pin=None,rest=None,shrink=0,selfc=True,damp=8):
    m=ob.modifiers.new('cloth','CLOTH');s=m.settings;c=m.collision_settings
    s.quality=q;s.mass=mass;s.tension_stiffness=s.compression_stiffness=tens;s.shear_stiffness=shear
    s.bending_stiffness=bend;s.air_damping=air;s.tension_damping=s.compression_damping=damp;s.shear_damping=damp;s.bending_damping=1
    c.collision_quality=cq;c.distance_min=dist;c.use_self_collision=selfc;c.self_distance_min=selfd;c.self_friction=8
    if pin: s.vertex_group_mass=pin;s.pin_stiffness=5
    if rest: s.rest_shape_key=ob.data.shape_keys.key_blocks[rest]
    s.shrink_min=shrink
    return m
def simulate(ob,n,label=''):
    sc=bpy.context.scene;sc.frame_start=1;sc.frame_end=n
    for m in ob.modifiers:
        if m.type=='CLOTH': m.point_cache.frame_start=1;m.point_cache.frame_end=n
    t=time.time()
    for f in range(1,n+1):
        sc.frame_set(f)
        if f%20==0: print(label,'frame',f,round(time.time()-t,1),'s',flush=True)
    return co(ob,True)
def vgroup(ob,name,w):
    g=ob.vertex_groups.new(name=name)
    for i,x in enumerate(w):
        if x>0: g.add([i],float(x),'REPLACE')
    return g
def smoothv(v,f,it=1,lam=.5):
    e=np.concatenate([np.stack([f[:,i],f[:,(i+1)%f.shape[1]]],1) for i in range(f.shape[1])])
    e=np.concatenate([e,e[:,::-1]])
    v=v.copy();c=np.bincount(e[:,0],minlength=len(v))[:,None]
    for _ in range(it):
        s=np.stack([np.bincount(e[:,0],v[e[:,1],k],len(v)) for k in range(3)],1)/np.maximum(c,1)
        v+=lam*(s-v)
    return v

# ---------- materials ----------
def img(path,data=False):
    i=bpy.data.images.load(path,check_existing=False)
    if data: i.colorspace_settings.name='Non-Color'
    return i
def pbr(name,bc=None,nor=None,rough=None,orm=None,vcol=False,nstr=1.,scale=1.,double=False,color=(1,1,1),alpha=False,rfac=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=not double
    t=m.node_tree;b=t.nodes['Principled BSDF'];L=t.links.new
    def tex(p,d):
        n=t.nodes.new('ShaderNodeTexImage');n.image=img(p,d)
        if scale!=1:
            u=t.nodes.new('ShaderNodeUVMap');u.uv_map='UVMap';mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,scale,1);L(u.outputs[0],mp.inputs[0]);L(mp.outputs[0],n.inputs[0])
        return n
    if bc:
        n=tex(bc,False);o=n.outputs[0]
        if vcol:
            a=t.nodes.new('ShaderNodeVertexColor');a.layer_name='Col'
            x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1
            L(o,x.inputs[6]);L(a.outputs[0],x.inputs[7]);o=x.outputs[2]
        L(o,b.inputs['Base Color'])
        if alpha: L(n.outputs[1],b.inputs['Alpha'])
    else: b.inputs['Base Color'].default_value=(*color,1)
    if orm:
        n=tex(orm,True);s=t.nodes.new('ShaderNodeSeparateColor');L(n.outputs[0],s.inputs[0])
        L(s.outputs[1],b.inputs['Roughness']);L(s.outputs[2],b.inputs['Metallic'])
        g=bpy.data.node_groups.get('glTF Material Output')
        if not g:
            g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
        gn=t.nodes.new('ShaderNodeGroup');gn.node_tree=g;L(s.outputs[0],gn.inputs[0])
    elif rough:
        n=tex(rough,True);s=t.nodes.new('ShaderNodeSeparateColor');L(n.outputs[0],s.inputs[0]);L(s.outputs[1],b.inputs['Roughness'])
    elif rfac is not None: b.inputs['Roughness'].default_value=rfac
    if nor:
        n=tex(nor,True);k=t.nodes.new('ShaderNodeNormalMap');k.inputs[0].default_value=nstr;L(n.outputs[0],k.inputs[1]);L(k.outputs[0],b.inputs['Normal'])
    return m
def save(name): bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/blender/{name}.blend',compress=True)
def glb(path,obs,anim=False,big=(),q=82):
    for i in bpy.data.images:      # colour/normal maps named in big stay 2k, the rest go to 1k
        if i.size[0]>1024 and not any(b in i.filepath for b in big): i.scale(1024,1024);i.pack()
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.hide_set(False);o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    kw=dict(filepath=path,export_format='GLB',use_selection=True,export_yup=True,export_apply=not anim,export_tangents=False,
      export_image_format='WEBP',export_image_quality=q,export_animations=anim,export_skins=anim)
    if anim: kw.update(export_animation_mode='ACTIONS',export_force_sampling=True,export_optimize_animation_size=True,export_def_bones=False)
    bpy.ops.export_scene.gltf(**kw);print('WROTE',path,os.path.getsize(path)//1024,'KB')

# ---------- check renders ----------
def studio(res=(900,1100),strength=.55,water=False):
    sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in sc.render.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x,sc.render.resolution_y=res;sc.eevee.taa_render_samples=48
    try: sc.eevee.use_raytracing=True
    except Exception: pass
    sc.view_settings.view_transform='AgX'
    w=bpy.data.worlds.new('dusk');sc.world=w;w.use_nodes=True
    t=w.node_tree;bg=t.nodes['Background'];g=t.nodes.new('ShaderNodeTexGradient');r=t.nodes.new('ShaderNodeValToRGB');c=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value=(0,math.pi/2,0)
    t.links.new(c.outputs['Generated'],mp.inputs[0]);t.links.new(mp.outputs[0],g.inputs[0]);t.links.new(g.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],bg.inputs[0])
    e=r.color_ramp.elements;e[0].color=(.02,.025,.04,1);e[1].color=(.10,.14,.24,1);x=e.new(.5);x.color=(.35,.30,.30,1);bg.inputs[1].default_value=strength
    def area(loc,size,p,col):
        l=bpy.data.lights.new('a','AREA');l.size=size;l.energy=p;l.color=col;o=bpy.data.objects.new('a',l);bpy.context.collection.objects.link(o)
        import mathutils
        o.location=loc;o.rotation_euler=(mathutils.Vector((0,0,.7))-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
    area((-4,3.0,3.5),2.0,260,(1,.80,.62));area((4,-3,3),3,60,(.55,.68,1))
    if water:
        o=mesh('water',[(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[(0,1,2,3)]);o.data.materials.append(pbr('water',color=(.004,.008,.012),rfac=.12))
def shot(path,loc,tgt,lens=60):
    import mathutils
    sc=bpy.context.scene;cam=sc.camera
    if not cam:
        cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));bpy.context.collection.objects.link(cam);sc.camera=cam
    cam.data.lens=lens;cam.data.clip_start=.02;cam.location=loc;cam.rotation_euler=(mathutils.Vector(tgt)-mathutils.Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=path;sc.render.image_settings.file_format='PNG';bpy.ops.render.render(write_still=True)
def sheet(paths,out,cols=4,h=900):
    ims=[]
    for p in paths:
        i=bpy.data.images.load(p,check_existing=False);w,hh=i.size;a=np.empty(w*hh*4,np.float32);i.pixels.foreach_get(a);ims.append(a.reshape(hh,w,4));bpy.data.images.remove(i)
    H,W=ims[0].shape[:2];rows=-(-len(ims)//cols);A=np.zeros((rows*H,cols*W,4),np.float32);A[...,3]=1
    for k,a in enumerate(ims):
        r=rows-1-k//cols;c=k%cols;A[r*H:r*H+H,c*W:c*W+W]=a
    o=bpy.data.images.new('s',cols*W,rows*H);o.pixels.foreach_set(A.ravel());o.filepath_raw=out;o.file_format='PNG';o.save()

# ---------- baking ----------
def cycles(samples):
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=samples;sc.cycles.use_denoising=False;sc.render.threads_mode='AUTO'
def bake(low,highs,kind,res,path,cage=.01,samples=8,dist=.35,margin=12):
    cycles(samples);t=time.time()
    i=bpy.data.images.new('bk',res,res,alpha=False,float_buffer=False);i.colorspace_settings.name='Non-Color'
    m=bpy.data.materials.new('bk');m.use_nodes=True;n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=i;m.node_tree.nodes.active=n;n.select=True
    old=list(low.data.materials);low.data.materials.clear();low.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    for h in highs: h.hide_render=False;h.select_set(True)
    low.select_set(True);bpy.context.view_layer.objects.active=low
    kw=dict(type=kind,margin=margin,use_clear=True)
    if highs: kw.update(use_selected_to_active=True,cage_extrusion=cage,max_ray_distance=cage*2.2)
    if kind=='AO':
        if not bpy.context.scene.world: bpy.context.scene.world=bpy.data.worlds.new('w')
        bpy.context.scene.world.light_settings.distance=dist
    if kind=='NORMAL': kw.update(normal_space='TANGENT')
    if highs:
        me=low
    bpy.ops.object.bake(**kw);i.filepath_raw=path;i.file_format='PNG';i.save()
    low.data.materials.clear();[low.data.materials.append(x) for x in old];bpy.data.images.remove(i);print('bake',kind,path.split('/')[-1],round(time.time()-t,1),'s',flush=True)
def subdiv(ob,n,name):
    d=ob.copy();d.data=ob.data.copy();d.name=name;bpy.context.collection.objects.link(d);d.modifiers.clear()
    m=d.modifiers.new('s','SUBSURF');m.levels=m.render_levels=n;m.quality=3;return applymods(d)
