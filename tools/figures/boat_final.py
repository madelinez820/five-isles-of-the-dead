import sys;sys.path.insert(0,'.')
from lib import *;from hull import *
import subprocess
from mathutils.bvhtree import BVHTree;from mathutils import Vector
T=ROOT+'/tex/';STAGE=sys.argv[-1]
Y=lambda p:np.stack([p[...,0],-p[...,1],p[...,2]],-1)
if STAGE=='bake':
    bpy.ops.wm.open_mainfile(filepath=ROOT+'/blender/boat1.blend');rng=np.random.default_rng(21)
    for o in list(bpy.data.objects):
        if o.name.startswith(('cam','a.','a','water','c1','c2','c3')) and o.type!='MESH' or o.name=='water': bpy.data.objects.remove(o)
    pall=bpy.data.objects['pall'];wood=[bpy.data.objects[n] for n in('hull_outer','hull_inner','frame','iron','rope','nails','bilge','coffin')]
    hi=subdiv(pall,2,'pall_hi');low=subdiv(pall,0,'pall_low');pall.hide_render=True;low=decimate(low,12500);low.name='pall_low'
    # ---- garland on the settled cloth
    dg=bpy.context.evaluated_depsgraph_get();bv=BVHTree.FromObject(hi,dg)
    cf=bpy.data.objects['coffin'];cv=co(cf);top=lambda f:np.interp(f,-cv[:,1][np.argsort(-cv[:,1])],cv[:,2][np.argsort(-cv[:,1])]) 
    zb=lambda f:.4789+(f-.52)*(.5445-.4789)/.9
    G=[]   # list of (points, normals)
    def hit(o,d):
        h=bv.ray_cast(Vector(o),Vector(d));return (np.array(h[0]),np.array(h[1])*(-1 if np.dot(h[1],d)>0 else 1)) if h[0] else None
    def swag(an,fun,sag,n=34):
        for (a0,za),(a1,zb_) in zip(an[:-1],an[1:]):
            P=[];Nn=[]
            for q in np.linspace(0,1,n):
                zz=za+(zb_-za)*q-sag*(1+.12*math.sin(a0*9))*(1-(2*q-1)**2)**.9;h=fun(a0+(a1-a0)*q,zz)
                if h: P.append(h[0]);Nn.append(h[1])
            if len(P)>5:
                P=np.array(P);Nn=np.array(Nn)
                for _ in range(5): P[1:-1]=(P[:-2]+2*P[1:-1]+P[2:])/4;Nn[1:-1]=(Nn[:-2]+2*Nn[1:-1]+Nn[2:])/4
                G.append((P+Nn*.016,Nn/np.linalg.norm(Nn,axis=1,keepdims=True)))
    for sd in(1,-1):
        an=[(f,zb(f)+.283) for f in(.15,.62,1.08,1.54,1.98)];swag(an,lambda f,z:hit((sd*1.2,-f,z),(-sd,0,0)),.125)
    swag([(-.215,zb(.12)+.285),(.215,zb(.12)+.285)],lambda x,z:hit((x,.9,z),(0,-1,0)),.10,26)
    swag([(-.155,zb(2.)+.285),(.155,zb(2.)+.285)],lambda x,z:hit((x,-3.2,z),(0,1,0)),.08,20)
    FV,FF,FU,FC=[],[],[],[]
    def patch(rows,cols,P,uv,c):
        b=sum(map(len,FV));FV.append(P.reshape(-1,3));FU.append(uv.reshape(-1,2));FC.append(np.tile(np.r_[c,1],(rows*cols,1)))
        for i in range(rows-1):
            for j in range(cols-1): k=b+i*cols+j;FF.append((k,k+1,k+cols+1,k+cols))
    def frame_(n,spin):
        n=n/np.linalg.norm(n);r=np.cross(n,[0,0,1.]);r/=np.linalg.norm(r)+1e-9;s=np.cross(n,r);c_,s_=math.cos(spin),math.sin(spin);return np.stack([r*c_+s*s_,-r*s_+s*c_,n],1)
    def flower(p,n,R,c):
        M=frame_(n,rng.random()*6.28)
        for ring_,(k,op,sc) in enumerate(((6,.42,1.),(4,.95,.66))):
            for i in range(k):
                a=6.283*(i+.5*ring_)/k+rng.normal(0,.12);oa=op+rng.normal(0,.13);L=R*sc*rng.uniform(.88,1.12);wd=L*rng.uniform(.52,.66)
                v=np.linspace(0,1,3);u=np.linspace(-1,1,3);P=np.zeros((3,3,3));U=np.zeros((3,3,2))
                for q in range(3):
                    r_=L*(.10+.90*v[q]);el_=oa-(.55*v[q]**2);w_=wd*[.30,1.0,.62][q]
                    P[q]=np.stack([np.full(3,r_*math.cos(el_)),u*w_,r_*math.sin(el_)+abs(u)*w_*.32*(1 if q else .3)+[0,0,0]],1);U[q]=np.stack([.25+u*.235,np.full(3,.02+.96*v[q])],1)
                ca,sa=math.cos(a),math.sin(a);P=P@np.array([[ca,sa,0],[-sa,ca,0],[0,0,1]]);patch(3,3,p+P@M.T,U,c*rng.uniform(.8,1.1))
    def leaf(p,d,n,L,c):
        d=d/np.linalg.norm(d);s=np.cross(n,d);s/=np.linalg.norm(s)+1e-9;n=np.cross(d,s);v=np.linspace(0,1,4);P=np.zeros((4,3,3));U=np.zeros((4,3,2));bend=rng.uniform(-.1,.55)
        for q in range(4):
            w_=L*.21*[.10,.95,.80,.03][q];u=np.array([-1,0,1.]);P[q]=p+d*L*v[q]*(1-.1*bend*v[q])-n*L*bend*.5*v[q]**2+u[:,None]*w_*s+(np.abs(u)*w_*.40)[:,None]*n;U[q]=np.stack([.75+u*.24,np.full(3,.01+.98*v[q])],1)
        patch(4,3,P,U,c)
    nfl=nlf=0
    for P,N_ in G:
        L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];at=lambda l:(np.array([np.interp(l,L,P[:,k]) for k in range(3)]),np.array([np.interp(l,L,N_[:,k]) for k in range(3)]))
        for l in np.arange(.01,L[-1],.0088):
            p,n=at(l);p2,_=at(min(l+.01,L[-1]));tg=p2-p+1e-6;tg/=np.linalg.norm(tg);sd_=np.cross(n,tg);a=rng.uniform(-1.45,1.45);o=math.cos(a)*n+math.sin(a)*sd_
            d=tg*rng.choice([-1,1])*rng.uniform(.3,1)+sd_*math.sin(a)*.9+n*rng.uniform(.05,.45)+V(0,0,-.35)
            leaf(p+o*.006,d,o+.3*n,rng.uniform(.040,.066),rng.uniform(.7,1.35)*np.array([1,1,1])*np.array([rng.uniform(.9,1.5),1,rng.uniform(.7,1)]));nlf+=1
        l=rng.random()*.02+.006
        while l<L[-1]:
            p,n=at(l);sd_=np.cross(n,V(0,0,1));e_=min(l,L[-1]-l);a=rng.uniform(-.95,.95);tg=np.cross(n,sd_)
            o=n*math.cos(a)+tg*math.sin(a)*.9;R=rng.uniform(.019,.031);k=rng.random()
            c=np.array([1,1,1.])*rng.uniform(.75,1.35) if k<.80 else (np.array([.55,.6,.6]) if k<.92 else np.array([1.5,9,9]))
            flower(p+o*.017,o+rng.normal(0,.22,3)+V(0,0,.12),R,c);nfl+=1;l+=R*rng.uniform(.95,1.9)
    # tails hanging from the fixing points
    fl=mesh('garland',np.concatenate(FV),FF,np.concatenate(FU));c=fl.data.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',np.concatenate(FC).astype(np.float32).ravel())
    print('flowers',nfl,'leaves',nlf,'tris',tris(fl),'pall',tris(low))
    fl.hide_render=True
    # ---- bakes
    for o in wood: o.hide_render=True
    bake(low,[hi],'NORMAL',2048,T+'pall_nraw.png',.012,4)
    for o in wood: o.hide_render=False
    fl.hide_render=False;hi.hide_render=True;bpy.context.view_layer.update()
    bake(low,[],'AO',1024,T+'pall_aoraw.png',samples=40,dist=.4)
    # vertex occlusion for every wooden part
    cycles(48);bpy.context.scene.world.light_settings.distance=.6
    for o in wood+[fl]:
        base=np.empty(len(o.data.vertices)*4,np.float32);o.data.color_attributes['Col'].data.foreach_get('color',base);base=base.reshape(-1,4)
        a=o.data.color_attributes.new('AO','FLOAT_COLOR','POINT');o.data.color_attributes.active_color=a;active(o)
        bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
        a=o.data.color_attributes['AO'];x=np.empty(len(base)*4,np.float32);a.data.foreach_get('color',x);ao=np.clip(x.reshape(-1,4)[:,:1],0,1);o.data.color_attributes.remove(a)
        p=co(o);z=p[:,2:3];k=.18+.82*ao**.9
        if o.name in('hull_inner','frame'): k=k*(.62+.38*np.clip((z-.02)/.20,0,1))
        if o.name=='hull_outer': k=.45+.55*ao
        if o.name=='garland': k=.30+.70*ao
        base[:,:3]*=k;o.data.color_attributes['Col'].data.foreach_set('color',base.ravel());o.data.color_attributes.active_color=o.data.color_attributes['Col'];o.data.color_attributes.render_color_index=0
    fl.data.materials.append(pbr('garland',T+'flora_bc.jpg',T+'flora_nor.jpg',orm=T+'flora_orm.jpg',vcol=True,double=True))
    bpy.data.objects.remove(pall);bpy.data.objects.remove(hi);save('boat2')
if STAGE=='final':
    bpy.ops.wm.open_mainfile(filepath=ROOT+'/blender/boat2.blend')
    low=bpy.data.objects['pall_low'];low.data.materials.clear();low.data.materials.append(pbr('pall_linen',T+'pall_bc.jpg',T+'pall_nor.jpg',orm=T+'pall_orm.jpg',double=True))
    obs=[o for o in bpy.data.objects if o.type=='MESH'];
    for o in obs: o.hide_render=False
    hull=[o for o in obs if o.data.materials[0].name=='old_wood'];active(hull[0]);[o.select_set(True) for o in hull];bpy.ops.object.join();bpy.context.object.name='boat_wood'
    obs=[o for o in bpy.data.objects if o.type=='MESH'];print({o.name:tris(o) for o in obs},'total',sum(map(tris,obs)));save('boat_final');glb(ROOT+'/out/boat.glb',obs,big=('hull_bc','hull_nor'))
