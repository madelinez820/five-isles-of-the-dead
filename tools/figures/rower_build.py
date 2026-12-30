import sys;sys.path.insert(0,'.')
from lib import *;from rpose import *
from mathutils import Matrix
T=ROOT+'/tex/';STAGE=sys.argv[-1];FPS=30;NF=150
Y=lambda p:np.stack([p[...,0],-p[...,1],p[...,2]],-1);C=np.diag([1,-1,1.]);S_=np.diag([-1,1,1.])
D=np.load(ROOT+'/blender/rower1.npz');EL,WR,G=D['EL'],D['WR'],D['G'];ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
ua=(EL-SHO)/np.linalg.norm(EL-SHO);fa=(WR-EL)/np.linalg.norm(WR-EL);a0,fw0,up0=oar_axes(**REST);hdir=(G-WR)/np.linalg.norm(G-WR)
RH=rot((1,0,0),-.30)
def spine_w(v):
    c=ss(.60,.86,v[:,2]);h=1-ss(.44,.60,v[:,2]);return dict(hips=h,spine=(1-h)*(1-c),chest=(1-h)*c)
def arm_chain(v,side):   # weights inside one arm, v on the +x side
    e=ss(-.045,.045,(v-EL)@((ua+fa)/np.linalg.norm(ua+fa)));h=ss(-.022,.018,(v-WR)@hdir)*ss(.05,.12,(v-SHO)@ua);h=h*(e>.5)
    return {f'upperarm.{side}':1-e,f'forearm.{side}':e*(1-h),f'hand.{side}':e*h}
def tunic_w(v):
    W=spine_w(v)
    for side,sx in(('R',1),('L',-1)):
        m=v*[sx,1,1];l=m[:,0]-(.150+.02*ss(.95,.80,m[:,2])*0);t=(m-SHO)@ua;wa=ss(-.030,.050,l)*ss(-.055,.085,t)*(m[:,2]>.60)
        ch=arm_chain(m,side)
        for k in W: W[k]=W[k]*(1-wa)
        for k,x in ch.items():
            if k.startswith('hand'): continue
            W[k]=x*wa
    return W
def head_w(v): h=ss(NECK[2]-.01,HEAD[2]-.05,v[:,2]);return dict(chest=(1-h)*.5,neck=(1-h)*.5+0*h,head=h)
def setw(o,W):
    for k,w in W.items(): vgroup(o,k,np.where(w>.004,w,0))
if STAGE=='bake':
    reset();rng=np.random.default_rng(4)
    nz=lambda v,f,s:np.sin(v@V(f,f*.7,-f*.4)+s+1.5*np.sin(v@V(-f*.5,f*.9,f*.6)+s*2))
    def col(o,c):
        a=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[np.clip(c,0,1),np.ones(len(c))].astype(np.float32).ravel())
    emi=bpy.data.materials.new('emi');emi.use_nodes=True;t=emi.node_tree;vc=t.nodes.new('ShaderNodeVertexColor');vc.layer_name='Col';em=t.nodes.new('ShaderNodeEmission');t.links.new(vc.outputs[0],em.inputs[0]);t.links.new(em.outputs[0],t.nodes['Material Output'].inputs[0])
    TAN=np.array([.235,.118,.070]);RED=np.array([.30,.095,.060]);HAIR=np.array([.013,.010,.008])
    def skin(v): return TAN*(1+.10*nz(v,60,1)+.07*nz(v,170,2)+.05*nz(v,420,3))[:,None]
    def blot(c,v,p,r,to,k): return c+(to-c)*(k*np.exp(-((v-p)**2).sum(1)/r**2))[:,None]
    # ---- skin parts
    P=[]   # name, verts, faces, target tris, weights
    v,f=D['arm_v'],D['arm_f'];c=skin(v);c=blot(c,v,EL-fa*.02,.035,RED*.85,.6)
    for off in(-.032,-.0105,.011,.031):
        for psi,rr,rad,k in((88,.043,.010,.65),(166,.036,.008,.6),(240,.03,.010,.5)): c=blot(c,v,polar(a0,fw0,up0,G,psi,rr,off),rad,RED,k)
    inn=ss(.0195,.0175,np.linalg.norm(np.cross(v-LOCK,a0),axis=1))*ss(.09,.07,np.linalg.norm(v-G,axis=1));c=c*(1-.45*inn[:,None])
    hairm=ss(-.02,.06,(v-EL)@fa)*ss(.24,.18,(v-EL)@fa)*ss(-.2,.7,((v-EL)-((v-EL)@fa)[:,None]*fa)@V(.3,-.2,.9)/.035);c=c*(1-.18*hairm*(.6+.4*nz(v,900,1)))[:,None]
    keep=((v-SHO)@ua>.10);
    def cut(v,f,k,extra=()):
        g=f[k[f].all(1)];u=np.unique(g);mp=-np.ones(len(v),int);mp[u]=np.arange(len(u));return (v[u],mp[g])+tuple(e[u] for e in extra)
    v,f,c=cut(v,f,keep,(c,))
    P.append(('armR',v,f,c,3300,arm_chain(v,'R')));P.append(('armL',v*[-1,1,1],f[:,::-1],c,3300,arm_chain(v,'L')))
    v,f=D['head_v'],D['head_f'];q=(v-HEAD)@RH;c=skin(v)
    for p,r_,k in(((0,.10,-.024),.016,.6),((.046,.06,-.02),.024,.35),((-.046,.06,-.02),.024,.35),((.083,-.015,0),.022,.6),((-.083,-.015,0),.022,.6)): c=blot(c,q,np.array(p),r_,RED,k)
    lip=np.exp(-((q[:,2]+.0525)/.007)**2-(q[:,0]/.021)**2)*(q[:,1]>.07);c=c+(np.array([.17,.055,.045])-c)*(.7*lip)[:,None]
    stub=ss(-.030,-.055,q[:,2])*ss(-.03,.02,q[:,1])*ss(-.135,-.10,q[:,2])*(1-lip);c=c*(1-.50*stub*(.75+.25*nz(v,1300,2)))[:,None]
    br=np.exp(-((q[:,2]-.0235)/.0045)**2)*ss(.008,.014,abs(q[:,0]))*ss(.050,.040,abs(q[:,0]))*(q[:,1]>.05);sock=np.exp(-((abs(q[:,0])-.031)/.016)**2-((q[:,2]-.004)/.011)**2)*(q[:,1]>.05)
    c=c*(1-.35*sock[:,None]);c=c+(HAIR*1.5-c)*(.8*br)[:,None]
    ear=((abs(q[:,0])>.073)&(abs(q[:,1]+.014)<.022)&(abs(q[:,2]+.004)<.034))
    hair=ss(.034,.020,q[:,1]+.35*np.maximum(-q[:,2],0)*0)*ss(-.088,-.066,q[:,2]+.25*(q[:,1]+.11)*0-.006*nz(v,240,5))*(~ear)*np.where(q[:,1]>-.03,ss(-.050,-.02,q[:,2]),1);c=c+(HAIR*(1+.5*nz(v,700,6))[:,None]-c)*(.93*hair)[:,None]
    v,f,c=cut(v,f,v[:,2]>.975,(c,));P.append(('head',v,f,c,4200,head_w(v)))
    v,f=D['foot_v'],D['foot_f'];c=skin(v)*.85;c=c*(1-.5*ss(.075,.04,v[:,2])*(.6+.4*nz(v,90,3)))[:,None];v,f,c=cut(v,f,v[:,2]<.30,(c,))
    P.append(('footR',v,f,c,1100,dict(root=np.ones(len(v)))));P.append(('footL',v*[-1,1,1],f[:,::-1],c,1100,dict(root=np.ones(len(v)))))
    # ---- cloth parts
    Q=[]
    fade=lambda v,b,k:np.array(b)*(1+.13*nz(v,17,k)+.08*nz(v,48,k+1)+.05*nz(v,130,k+2))[:,None]
    v,f=smoothv(D['tun_v'],D['tun_f'],3,.5),D['tun_f'];c=fade(v,(.040,.046,.060),1);sw=np.exp(-((v[:,1]+1.50)/.08)**2-(v[:,0]/.10)**2)*ss(.62,.80,v[:,2]);c=c*(1-.35*sw)[:,None];sun=ss(.93,1.0,v[:,2]);c=c*(1+.7*sun)[:,None]
    Q.append(('tunic',v,f,c,10500,tunic_w(v),D['tun0']))
    v,f=D['tro_v'],D['tro_f'];c=fade(v,(.085,.066,.048),4);kn=np.exp(-((v*[1,1,1]-np.where(v[:,:1]>0,1,-1)*np.array([[KNEE[0],0,0]])-[0,KNEE[1],KNEE[2]+.05])**2).sum(1)/.07**2);c=c*(1+.7*kn)[:,None];c=c*(1-.45*ss(.30,.18,v[:,2]))[:,None]
    Q.append(('trousers',v,f,c,6300,dict(root=np.ones(len(v))),D['tro0']))
    v,f=D['ker_v'],D['ker_f'];RC=(.150,.026,.020);Q.append(('ker',v,f,fade(v,RC,7),2900,dict(head=np.ones(len(v))),v))
    def strip(path,nrm_,w,n=26,m=9,fold=.004,ph=0,thick=0):
        path=np.asarray(path,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];l=np.linspace(0,t[-1],n);p=np.stack([np.interp(l,t,path[:,k]) for k in range(3)],1);N=np.stack([np.interp(l,t,np.asarray(nrm_,float)[:,k]) for k in range(3)],1)
        for _ in range(4): p[1:-1]=(p[:-2]+2*p[1:-1]+p[2:])/4
        d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);s=np.cross(d,N);s/=np.linalg.norm(s,axis=1,keepdims=True);N=np.cross(s,d);u=np.linspace(-1,1,m);w=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(w)),w)
        X=p[:,None]+s[:,None]*(u[None]*w[:,None])[...,None]+N[:,None]*(fold*np.cos(u[None]*5.2+ph+.8*np.sin(np.linspace(0,3,n))[:,None])*np.linspace(1,.75,n)[:,None]+fold)[...,None]
        i=np.arange(n*m).reshape(n,m);return X.reshape(-1,3),np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
    def lump(cones,k,h=.0022):
        A=np.array([x for c_ in cones for x in c_[:2]]);lo=A.min(0)-.03;g=grid(lo,A.max(0)+.03,h);d=None
        for a_,b_,r0,r1 in cones: q_=cone(g,a_,b_,r0,r1);d=q_ if d is None else smin(d,q_,k)
        v,f=surfnet(d,lo,h);return smoothv(v,f,2),f
    K=D['K'];LW=lambda *x:HEAD+RH@np.array(x,float);kl=(K-HEAD)@RH;bk=RH@V(0,-1,-.25);bk/=np.linalg.norm(bk)
    kk=K+bk*.012;v,f=lump([(kk+V(-.010,0,.008),kk+V(.009,.0,-.007),.0105,.0095),(kk+V(-.007,.002,-.010),kk+V(.008,.003,.010),.008,.009),(kk+V(-.045,.022,.012),kk+V(-.008,0,.002),.0045,.009),(kk+V(.045,.022,.012),kk+V(.008,0,.002),.0045,.009)],.004)
    Q.append(('knot',v,f,fade(v,RC,7)*.85,420,dict(head=np.ones(len(v))),v))
    for sg,L,ph in((-1,.150,0.),(1,.115,2.)):
        z=np.linspace(0,1,9);pth=np.array([kk+V(sg*(.006+.030*t**1.2),-.006-.020*math.sin(t*2.6)-.014*t,-.004-L*t) for t in z]);v,f=strip(pth,np.tile([0,-1,.15],(9,1)),[.007,.015,.020,.023,.024,.022,.010],22,9,.0035,ph)
        h_=ss(1.12,.98,v[:,2])*0;Q.append((f'tail{sg}',v,f,fade(v,RC,7),330,dict(head=np.ones(len(v))),v))
    # sash wound round the waist, two turns, knotted at the left hip
    tv_=D['tun_v'];zc=.548;an=np.linspace(-np.pi,np.pi,97)[:-1];cy=-1.432;n=an.size
    tv_=smoothv(tv_,D['tun_f'],3,.5);near=(abs(tv_[:,2]-zc)<.022)&(np.hypot(tv_[:,0],tv_[:,1]-cy)<.215);pa=np.arctan2(tv_[near,1]-cy,tv_[near,0]);pr=np.hypot(tv_[near,1]-cy,tv_[near,0]);r_=np.array([(lambda x:np.percentile(x,80) if len(x) else np.nan)(pr[np.abs((pa-t+np.pi)%(2*np.pi)-np.pi)<.12]) for t in an]);ok_=~np.isnan(r_);print('sash radius',np.nanmin(r_).round(3),np.nanmax(r_).round(3),'gaps',(~ok_).sum());r_=np.interp(an,an[ok_],r_[ok_],period=2*np.pi)
    for _ in range(6): r_=(np.roll(r_,1)+2*r_+np.roll(r_,-1))/4
    m=17;u=np.linspace(-1,1,m);X=np.zeros((n,m,3))
    for i,t in enumerate(an):
        tw=.35*np.sin(t+.5);pf=.007+.010*np.sqrt(np.maximum(1-u**2,0))+.0032*np.cos(u*8.5+1.2*math.sin(2*t)+tw*3)-.010*(abs(u)==1)
        X[i]=np.stack([(r_[i]+pf)*math.cos(t),cy+(r_[i]+pf)*math.sin(t),zc+.012*math.sin(t+.6)+u*.040+.0*pf],1)
    i=np.arange(n*m).reshape(n,m);j=np.roll(i,-1,0);v=X.reshape(-1,3);f=np.stack([i[:,:-1],j[:,:-1],j[:,1:],i[:,1:]],-1).reshape(-1,4)
    SC=(.105,.030,.022);Q.append(('sash',v,f,fade(v,SC,9),1700,spine_w(v),v))
    kt=np.argmin(abs(an-2.75));hp=X[kt,m//2]+V(-.008,0,0);o_=V(math.cos(2.75),math.sin(2.75),0)
    v,f=lump([(hp+V(0,-.014,.010),hp+V(0,.014,-.010),.015,.014),(hp+V(0,.012,.012),hp+V(0,-.012,-.010),.012,.013)],.005,.003);Q.append(('knot2',v,f,fade(v,SC,9)*.85,300,spine_w(v),v))
    for g,L in((-.012,.17),(.016,.125)):
        pth=[]
        for t in np.linspace(0,1,9):
            z=hp[2]-.012-L*t;y=hp[1]+g*(1+1.6*t);nb=(abs(tv_[:,2]-z)<.03)&(abs(tv_[:,1]-y)<.03)&(tv_[:,0]<0);x=(tv_[nb,0].min() if nb.any() else hp[0])-.010;pth.append((min(x,hp[0]+.02) if t<.15 else x,y,z))
        v,f=strip(pth,np.tile([-1,0,0.2],(9,1)),[.010,.020,.027,.029,.030,.030,.028],20,9,.0040,g*90);Q.append((f'end{g}',v,f,fade(v,SC,9),300,spine_w(v),v))
    def build(parts,name,cloth_):
        his=[];lows=[]
        for p in parts:
            n_,v,f,c,tt,W=p[:6];o=mesh(n_,Y(v),f[:,::-1]);col(o,c);setw(o,W)
            if cloth_:   # flat pattern comes from the garment before the wrinkles
                setco(o,Y(p[6]));active(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.25,island_margin=.0,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT');setco(o,Y(v))
            h_=subdiv(o,2 if cloth_ and len(f)<14000 else 0,n_+'_hi');h_.data.materials.append(emi);his.append(h_)
            l=decimate(subdiv(o,0,n_+'_lo'),tt)
            if not cloth_:
                active(l);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.0);bpy.ops.object.mode_set(mode='OBJECT')
            lows.append(l);bpy.data.objects.remove(o)
        active(lows[0]);[l.select_set(True) for l in lows];bpy.ops.object.join();low=bpy.context.object;low.name=name
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(margin=.004,rotate=True);bpy.ops.object.mode_set(mode='OBJECT')
        me=low.data;me.calc_loop_triangles();uvd=np.empty(len(me.loops)*2,np.float32);me.uv_layers.active.data.foreach_get('uv',uvd);uvd=uvd.reshape(-1,2);vv=co(low);at=au=0
        for t_ in me.loop_triangles:
            a_,b_,c_=[vv[k] for k in t_.vertices];at+=np.linalg.norm(np.cross(b_-a_,c_-a_))/2;p_,q_,r_=[uvd[k] for k in t_.loops];au+=abs((q_[0]-p_[0])*(r_[1]-p_[1])-(q_[1]-p_[1])*(r_[0]-p_[0]))/2
        print(name,'tris',tris(low),'metres per UV unit',round(math.sqrt(at/au),3),flush=True);return low,his
    for parts,nm,cl,res in((P,'skin',False,1024),(Q,'cloth',True,2048)):
        low,his=build(parts,'rower_'+nm,cl)
        bake(low,his,'NORMAL',res,T+f'r{nm}_nraw.png',.006,4,margin=6);bake(low,his,'EMIT',res,T+f'r{nm}_col.png',.006,1,margin=6)
        for h_ in his: bpy.data.objects.remove(h_)
    bake(bpy.data.objects['rower_cloth'],[],'AO',1024,T+'rcloth_aoraw.png',samples=40,dist=.3,margin=6);bake(bpy.data.objects['rower_skin'],[],'AO',1024,T+'rskin_aoraw.png',samples=40,dist=.3,margin=6)
    for o in bpy.data.objects:
        if o.type=='MESH': o.data.color_attributes.remove(o.data.color_attributes['Col'])
    save('rower2')
else:
    bpy.ops.wm.open_mainfile(filepath=ROOT+'/blender/rower2.blend');rng=np.random.default_rng(8)
    skin,clo=bpy.data.objects['rower_skin'],bpy.data.objects['rower_cloth']
    for o,m in((skin,pbr('skin',T+'rskin_bc.jpg',T+'rskin_nor.jpg',orm=T+'rskin_orm.jpg')),(clo,pbr('worn_cloth',T+'rcloth_bc.jpg',T+'rcloth_nor.jpg',orm=T+'rcloth_orm.jpg',double=True))): o.data.materials.clear();o.data.materials.append(m)
    # ---- oars, built along the rest axis (right), blade vertical-ish in the water
    wood=pbr('oar_wood',T+'oar_bc.jpg',T+'oar_nor.jpg',orm=T+'oar_orm.jpg',vcol=True)
    def oar():
        L=np.r_[-(GRIP+.065),-(GRIP+.062),-(GRIP+.05),-GRIP,-(GRIP-.05),-(GRIP-.075),-(GRIP-.095),-.30,-.12,-.115,0,.115,.12,.6,1.1,1.36,1.46,1.56,1.70,1.86,2.0,2.045,2.06]
        w=np.r_[.010,.0155,.0175,.0170,.0170,.0175,.022,.0235,.0235,.0262,.0262,.0262,.0235,.0225,.020,.0185,.030,.047,.060,.066,.067,.064,.056]
        t=np.r_[.010,.0155,.0175,.0170,.0170,.0175,.022,.0235,.0235,.0262,.0262,.0262,.0235,.0225,.020,.0180,.0150,.0115,.0095,.0080,.0065,.0055,.0045]
        m=14;an=np.arange(m)*2*np.pi/m;sec=[]
        for l,ww,tt in zip(L,w,t):
            e=1 if l<1.4 else .75;cs,sn=np.cos(an),np.sin(an);sec.append(LOCK-a0*l+fw0*(np.sign(sn)*abs(sn)**e*tt)[:,None]+up0*(np.sign(cs)*abs(cs)**e*ww)[:,None])
        sec=np.array(sec);v=sec.reshape(-1,3);f=[];uv=[];n=len(L);c=.115+.1115*2
        for i in range(n-1):
            for j in range(m):
                j2=(j+1)%m;f.append((i*m+j,i*m+j2,(i+1)*m+j2,(i+1)*m+j));k=lambda q:c+(abs((q/m*2)%2-1)-.5)*.075;uv+=[(k(j),L[i]/2),(k(j+1),L[i]/2),(k(j+1),L[i+1]/2),(k(j),L[i+1]/2)]
        f=np.array(f);uv=np.array(uv).reshape(-1,4,2);vol=sum(np.dot(v[q[0]],np.cross(v[q[1]]-v[q[0]],v[q[2]]-v[q[0]])) for q in f-0)
        ctr=v-(LOCK+((v-LOCK)@a0)[:,None]*a0);q=f[m*6];nn=np.cross(v[q[1]]-v[q[0]],v[q[2]]-v[q[0]]);
        if nn@ctr[q[0]]<0: f=f[:,::-1];uv=uv[:,::-1]
        F=[tuple(x) for x in f];U=list(uv.reshape(-1,2))
        lev=np.repeat(L,m);co_=np.ones((len(v),3))*[1.0,.95,.86]
        co_[(abs(lev)<.118)]=[.42,.27,.18]                 # leather collar
        co_[lev<-(GRIP-.08)]=[1.25,1.12,.95]               # hand-polished grip
        wet=ss(1.30,1.62,lev);co_=co_*(1-.45*wet[:,None]);return v,F,U,co_
    v,F,U,cc=oar();obs=[]
    for side in('R','L'):
        vv=v if side=='R' else v*[-1,1,1];fl=F if side=='L' else [q[::-1] for q in F];ul=np.array(U).reshape(-1,4,2);ul=ul if side=='L' else ul[:,::-1]
        o=mesh('oar_'+side,Y(vv),fl,ul.reshape(-1,2),True,wood);a=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[cc,np.ones(len(cc))].astype(np.float32).ravel());vgroup(o,'oar.'+side,np.ones(len(vv)));obs.append(o)
    active(obs[0]);obs[1].select_set(True);bpy.ops.object.join();oars=bpy.context.object;oars.name='oars'
    # ---- armature
    ad=bpy.data.armatures.new('rower_rig');rig=bpy.data.objects.new('rower_rig',ad);bpy.context.collection.objects.link(rig);active(rig);bpy.ops.object.mode_set(mode='EDIT')
    BN=[('root',V(0,-1.44,.0),V(0,-1.44,.2),None),('hips',PEL,WAIST,'root'),('spine',WAIST,CHEST,'hips'),('chest',CHEST,NECK,'spine'),('neck',NECK,HEAD-V(0,.02,.03),'chest'),('head',HEAD-V(0,.02,.03),HEAD+V(0,-.03,.10),'neck')]
    for sd,sx in(('R',1),('L',-1)):
        m=np.array([sx,1,1]);BN+=[('upperarm.'+sd,SHO*m,EL*m,'chest'),('forearm.'+sd,EL*m,WR*m,'upperarm.'+sd),('hand.'+sd,WR*m,G*m,'forearm.'+sd),('oar.'+sd,LOCK*m,(LOCK+a0*.3)*m,'root')]
    for n,h,t,p in BN:
        b=ad.edit_bones.new(n);b.head=Y(h);b.tail=Y(t)
        if p: b.parent=ad.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in(skin,clo,oars): o.parent=rig;m=o.modifiers.new('arm','ARMATURE');m.object=rig
    # ---- stroke : push rowing, facing the bow; 5.0 s
    tt=np.arange(NF)/NF
    def curve(keys):
        k=np.array(keys);x=np.interp((tt[:,None]),k[:,0],np.arange(len(k)))[:,0];i=np.clip(x.astype(int),0,len(k)-2);u=x-i;u=u*u*(3-2*u);y=k[i,1]*(1-u)+k[i+1,1]*u
        g=np.exp(-.5*(np.arange(-15,16)/4.)**2);g/=g.sum();return np.convolve(np.r_[y[-15:],y,y[:15]],g,'valid')
    phi=curve([(0,-30),(.05,-30),(.38,8.5),(.47,9),(.86,-30),(1,-30)]);el=curve([(0,17.5),(.06,20.3),(.33,19.8),(.45,9.8),(.80,9.2),(.93,10.8),(1,17.5)])
    lean=curve([(0,-6.5),(.10,-5),(.36,8.5),(.48,7.5),(.84,-6.5),(1,-6.5)]);nod=curve([(0,0),(.36,-3),(.62,3),(1,0)])
    def T_(R,p0,p1): M=np.eye(4);M[:3,:3]=R;M[:3,3]=p1-R@p0;return M
    ap=lambda M,p:M[:3,:3]@p+M[:3,3]
    frm=lambda d,n:(lambda e:np.stack([e,np.cross(n,e),n],1))(d/np.linalg.norm(d))
    pn=lambda s,e,w:(lambda n:n/np.linalg.norm(n))(np.cross(e-s,w-e))
    n0=pn(SHO,EL,WR);al0=math.atan2(fa@up0,fa@fw0);M0=np.stack([a0,fw0,up0],1);reach=[];wristang=[]
    for b in rig.pose.bones: b.rotation_mode='QUATERNION'
    rest={b.name:np.array(b.matrix_local) for b in ad.bones};act=bpy.data.actions.new('Row');rig.animation_data_create();rig.animation_data.action=act;sc=bpy.context.scene;sc.render.fps=FPS;sc.frame_start=0;sc.frame_end=NF
    prev={}
    for fr in range(NF+1):
        k=fr%NF;W={};th=-math.radians(lean[k]);R1=rot((1,0,0),th*.35);W['root']=np.eye(4);W['hips']=np.eye(4)
        W['spine']=T_(rot((1,0,0),th*.55),PEL,PEL);W['chest']=W['spine']@T_(rot((1,0,0),th*.45),WAIST+V(0,.02,.10),WAIST+V(0,.02,.10))
        W['neck']=W['chest']@T_(rot((1,0,0),-th*.35),NECK,NECK);W['head']=W['neck']@T_(rot((1,0,0),-th*.35+math.radians(nod[k])),HEAD-V(0,.02,.03),HEAD-V(0,.02,.03))
        for sd,sx in(('R',1),('L',-1)):
            kk=(k-(2 if sx<0 else 0))%NF;p_=math.radians(phi[kk]);e_=math.radians(el[kk]+(.5 if sx<0 else 0));a,fw,up=oar_axes(p_,e_);g=LOCK+a*GRIP
            sh=ap(W['chest'],SHO)+V(0,.022*(phi[kk]+8)/22,0);rho=0
            for _ in range(8):
                f2=math.cos(rho)*fw+math.sin(rho)*up;u2=-math.sin(rho)*fw+math.cos(rho)*up;RHm=np.stack([a,f2,u2],1)@M0.T;w=g+RHm@(WR-G);e,L=ik(sh,w,POLE);d=(w-e)/np.linalg.norm(w-e);rho=.5*rho+.5*.8*(math.atan2(d@up,d@fw)-al0)
            reach.append(L);wristang.append(math.degrees(math.acos(np.clip((RHm@hdir)@d,-1,1))));n=pn(sh,e,w)
            Mu=T_(frm(e-sh,n)@frm(EL-SHO,n0).T,SHO,sh);Mf=T_(frm(w-e,n)@frm(WR-EL,n0).T,EL,e);Mh=T_(RHm,G,g);Mo=T_(np.stack([a,fw,up],1)@M0.T,LOCK,LOCK)
            for nme,M in(('upperarm.',Mu),('forearm.',Mf),('hand.',Mh),('oar.',Mo)):
                if sx<0: q=np.diag([-1,1,1,1.]);M=q@M@q
                W[nme+sd]=M
        c4=np.diag([1,-1,1,1.]);pose={n:c4@M@c4@rest[n] for n,M in W.items()}
        for b in ad.bones:
            pm=pose[b.name]
            if b.parent: bas=np.linalg.inv(np.linalg.inv(rest[b.parent.name])@rest[b.name])@np.linalg.inv(pose[b.parent.name])@pm
            else: bas=np.linalg.inv(rest[b.name])@pm
            pb=rig.pose.bones[b.name];l,q,_=Matrix(bas.tolist()).decompose()
            if b.name in prev and prev[b.name].dot(q)<0: q.negate()
            prev[b.name]=q.copy();pb.location=l;pb.rotation_quaternion=q;pb.keyframe_insert('location',frame=fr);pb.keyframe_insert('rotation_quaternion',frame=fr)
    print('arm reach max',max(reach),'of',UA+FA,'wrist bend',min(wristang),max(wristang),'rest',math.degrees(math.acos(hdir@fa)))
    print('tris',{o.name:tris(o) for o in(skin,clo,oars)},sum(map(tris,(skin,clo,oars))));sc.frame_set(0);save('rower_final');glb(ROOT+'/out/rower.glb',[rig,skin,clo,oars],True,big=('rcloth_nor',))
