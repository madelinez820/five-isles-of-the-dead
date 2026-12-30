import sys;sys.path.insert(0,'.')
from lib import *;from rpose import *
reset();rng=np.random.default_rng(5);out={}
Y=lambda p:np.stack([p[...,0],-p[...,1],p[...,2]],-1)
a,fw,up=oar_axes(**REST);G=LOCK+a*GRIP;WR=polar(a,fw,up,G,WR_PSI,WR_R,.004);EL,_=ik(SHO,WR,POLE);print('elbow',EL,'wrist',WR,'grip',G,'reach',_)
def mir(v,f): return v*[-1,1,1],f[:,::-1]
def torso(P,g=0.):
    d=ell(P,CHEST+V(0,.0,.0),(.158+g,.115+g,.20+g),rot((1,0,0),-.22))
    d=smin(d,ell(P,WAIST,(.135+g,.10+g,.15+g)),.09);d=smin(d,ell(P,PEL+V(0,-.0,.0),(.168+g,.125+g,.125+g)),.08)
    d=smin(d,cone(P,SHO*[-.92,1,1],SHO*[.92,1,1],.057+g,.057+g),.08);return smin(d,cone(P,NECK-V(0,.02,.05),HEAD-V(0,.02,.02),.060+g,.053+g),.045)
# ---------- arm + gripping hand (bare forearm), 2 mm field
h=.002;lo=np.minimum.reduce([SHO,EL,WR,G])-.085;hi=np.maximum.reduce([SHO,EL,WR,G])+.075
P=grid(lo,hi,h);print('arm grid',P.shape,flush=True)
mid=EL*.68+WR*.32;hn=np.cross(WR-EL,fw);hn/=np.linalg.norm(hn)
d=smin(cone(P,SHO,EL,.048,.035),cone(P,EL,mid,.036,.0385),.014);d=smin(d,cone(P,mid,WR,.0375,.0240),.02)
d=smin(d,ell(P,EL-(WR-EL)/np.linalg.norm(WR-EL)*.014,(.021,.021,.021)),.012)          # olecranon
pol=lambda psi,r,off:polar(a,fw,up,G,psi,r,off)
wp=V(0,0,0);H_=None
fing=[(-.032,.0092,1.0),(-.0105,.0096,1.06),(.0110,.0092,1.0),(.0310,.0080,.86)]      # index (inboard) .. little
for off,r,L in fing:                                                                   # metacarpals = back of the hand
    mc=cone(P,WR*.86+pol(60,.05,off*.5)*.14+(-a)*off*.35,pol(88,.0345,off),.0125,.0108);H_=mc if H_ is None else smin(H_,mc,.014)
H_=smin(H_,cone(P,WR,pol(40,.052,.002),.020,.018),.014)
H_=smin(H_,cone(P,pol(12,.066,-.022),pol(2,.040,-.040),.0150,.0125),.012)              # thenar
d=smin(d,H_,.018)
Fg=None
for k,(off,r,L) in enumerate(fing):
    A=[pol(88,.0345,off),pol(88+80*L,.0305,off*1.01),pol(88+80*L+58*L,.0268,off*1.0),pol(88+80*L+58*L+52*L,.0262,off*.98)]
    q=smin(cone(P,A[0],A[1],r*1.12,r*1.0),cone(P,A[1],A[2],r*1.02,r*.92),.003);q=smin(q,cone(P,A[2],A[3],r*.93,r*.80),.003)
    q=smin(q,ell(P,A[0]+up*.001,(r*1.18,)*3),.004);Fg=q if Fg is None else np.minimum(Fg,q)
T=[pol(6,.043,-.040),pol(-38,.0345,-.047),pol(-88,.0285,-.040),pol(-128,.0275,-.026)]
th=smin(cone(P,T[0],T[1],.0128,.0112),cone(P,T[1],T[2],.0112,.0100),.004);th=smin(th,cone(P,T[2],T[3],.0102,.0082),.003)
d=smin(d,Fg,.0075);d=smin(d,th,.008)
# extensor tendons + knuckle creases + a vein or two
hd=np.linalg.norm(np.cross(P-(LOCK),a),axis=-1);d=np.maximum(d,.0172-hd)              # never enter the handle
nz_=np.sin(P[...,0]*310+np.sin(P[...,2]*170)*2)*np.sin(P[...,1]*290+np.sin(P[...,0]*140)*2);d=d-.00022*nz_
v,f=surfnet(d,lo,h);v=smoothv(v,f,2,.4);out['arm_v'],out['arm_f']=v,f;print('arm',len(v),flush=True)
# ---------- head + neck
h=.0032;C_=HEAD;lo=C_-V(.12,.17,.20);hi=C_+V(.12,.19,.17);P=grid(lo,hi,h);R=rot((1,0,0),-.30);q=(P-C_)@R   # nods down; local axes: y forward
e=lambda c,r:ell(q,c,r)
d=smin(e((0,-.022,.030),(.076,.094,.088)),e((0,.030,-.030),(.058,.062,.074)),.05)
d=smin(d,e((0,.052,-.078),(.034,.034,.022)),.035)                                       # chin
for s in(-1,1):
    d=smin(d,cone(q,(s*.056,-.005,-.040),(s*.020,.062,-.078),.017,.014),.03)             # jaw
    d=smin(d,e((s*.046,.052,-.018),(.020,.020,.014)),.03)                                # cheekbone
    d=smin(d,cone(q,(s*.010,.082,.020),(s*.046,.066,.022),.0085,.0085),.018)             # brow
    d=smax(d,-e((s*.031,.088,.004),(.0165,.013,.0105)),.014)                             # orbit
    d=smin(d,e((s*.031,.0715,.003),(.0125,.0115,.0105)),.004)                            # closed lid
    ear=np.maximum(e((s*.079,-.016,-.004),(.0085,.019,.031)),-e((s*.088,-.012,.0),(.007,.011,.020)));d=smin(d,ear,.007)
d=smin(d,cone(q,(0,.080,.014),(0,.103,-.024),.0065,.0095),.010);[None for _ in()]
for s in(-1,1): d=smin(d,e((s*.0105,.090,-.027),(.0070,.0085,.0060)),.006)
d=smin(d,e((0,.079,-.0475),(.022,.0095,.0052)),.006);d=smin(d,e((0,.077,-.0575),(.019,.0095,.0058)),.005);d=smax(d,-cone(q,(-.021,.088,-.0525),(.021,.088,-.0525),.0016,.0016),.003)
d=smin(d,cone(P,NECK-V(0,.02,.05),HEAD-V(0,.028,.03),.062,.054),.03)
for s in(-1,1): d=smin(d,cone(P,NECK+V(s*.03,.035,-.02),HEAD+V(s*.062,-.030,-.02),.013,.014),.02)
v,f=surfnet(d,lo,h);v=smoothv(v,f,2,.4);out['head_v'],out['head_f']=v,f
# kerchief shell from the skull field
sk=np.minimum(d,e((0,-.022,.036),(.080,.099,.090)))
cut=q[...,2]-(.036+.30*q[...,1]+0*q[...,0])                                              # line: brow to nape
v,f=surfnet(sk-.0065,lo,h*1.0);
lv=(v-C_)@R;keep=lv[:,2]>.018+.60*lv[:,1];fk=f[keep[f].all(1)];used=np.unique(fk);mp=-np.ones(len(v),int);mp[used]=np.arange(len(used));kv,kf=v[used],mp[fk]
# ---------- foot + shin
h=.003;lo=ANK-V(.075,.08,.13);hi=V(ANK[0]+.075,ANK[1]+.21,.36);P=grid(lo,hi,h)
yaw=rot((0,0,1),-.18);fp=lambda x,y,z:np.array([ANK[0],ANK[1],.034])+yaw@V(x,y,z)
sh_=KNEE+(ANK-KNEE)*.45
d=cone(P,sh_,ANK,.048,.034);d=smin(d,cone(P,fp(0,-.028,.034),fp(0,-.02,.055),.030,.030),.03);d=smin(d,cone(P,ANK,fp(0,.10,.034),.034,.022),.035);d=smin(d,cone(P,fp(-.018,.12,.020),fp(.022,.105,.018),.020,.018),.02)
d=smin(d,ell(P,ANK+V(.033,0,0),(.012,.013,.013)),.012);d=smin(d,ell(P,ANK+V(-.033,.004,.004),(.012,.013,.013)),.012)
for k,(x,y,r) in enumerate([(-.030,.172,.0125),(-.010,.176,.0092),(.006,.170,.0088),(.021,.160,.0085),(.034,.147,.0085)]): d=smin(d,cone(P,fp(x*.92,y-.045,.018),fp(x,y,.0105),r*1.05,r),.0055)
d=np.maximum(d,.0345-P[...,2]);v,f=surfnet(d,lo,h);v=smoothv(v,f,2,.4);out['foot_v'],out['foot_f']=v,f
# ---------- collider body
h=.011;lo=V(-.36,-1.66,.26);hi=V(.36,-.80,1.12);P=grid(lo,hi,h)
Pm=P.copy();Pm[...,0]=np.abs(Pm[...,0])
legs=smin(cone(Pm,HIPJ,KNEE,.080,.056),cone(Pm,KNEE,ANK,.055,.038),.03);arm=smin(cone(Pm,SHO,EL,.052,.040),cone(Pm,EL,WR,.042,.028),.02)
B0=torso(P);body=smin(smin(B0,legs,.04),arm,.02);v,f=surfnet(body,lo,h);v=smoothv(v,f,2)
bod=mesh('rbody',Y(v),f[:,::-1]);collider(bod,.005,14)
seat=mesh('seat',Y(np.array([[-.6,-1.545,.285],[.6,-1.545,.285],[.6,-1.295,.285],[-.6,-1.295,.285],[-.6,-1.545,.25],[.6,-1.545,.25],[.6,-1.295,.25],[-.6,-1.295,.25]])),[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]);collider(seat,.004,20)
def bs2(v,f,it=25):
    e=np.concatenate([np.sort(f[:,[i,(i+1)%4]],1) for i in range(4)]);u,c=np.unique(e,axis=0,return_counts=True);e=u[c==1];nb=np.bincount(e.ravel(),minlength=len(v));v=v.copy();m=nb>=2
    for _ in range(it):
        t=np.stack([np.bincount(e[:,0],v[e[:,1],k],len(v))+np.bincount(e[:,1],v[e[:,0],k],len(v)) for k in range(3)],1);v[m]+=.6*(t[m]/nb[m][:,None]-v[m])
    return smoothv(v,f,2,.3)
def shell(D,lo,h,keepf,sm_=4):
    v,f=surfnet(D,lo,h);v=smoothv(v,f,sm_);k=keepf(v);fk=f[k[f].all(1)]
    # largest connected piece
    par=np.arange(len(v))
    lab=np.arange(len(v))
    for _ in range(400):
        m=lab[fk].min(1);new=lab.copy();np.minimum.at(new,fk.ravel(),np.repeat(m,4));
        if (new==lab).all(): break
        lab=new
    l,c=np.unique(lab[fk[:,0]],return_counts=True);fk=fk[lab[fk[:,0]]==l[c.argmax()]]
    u=np.unique(fk);mp=-np.ones(len(v),int);mp[u]=np.arange(len(u));return v[u],mp[fk]
# trousers, to below the knee
h=.0115;lo=V(-.40,-1.68,.12);hi=V(.40,-.72,.72);P=grid(lo,hi,h);Pm=P.copy();Pm[...,0]=np.abs(Pm[...,0])
D=smin(smin(cone(Pm,HIPJ,KNEE,.106,.080),cone(Pm,KNEE,KNEE+(ANK-KNEE)*.80,.080,.072),.03),ell(P,PEL,(.185,.142,.15)),.05)
D=np.maximum(D,.296-P[...,2]) if False else D
shin=(ANK-KNEE)/np.linalg.norm(ANK-KNEE)
def kt(v):
    m=np.abs(v)*[1,0,0]+v*[0,1,1];t=(m-KNEE)@shin;return ((t<.235)|(v[:,1]<-1.2))&(v[:,2]<.56+.0*v[:,0])
tv,tf=shell(D,lo,h,kt);tv=bs2(tv,tf);out['tro0']=tv.copy()
# lift the part that starts inside the seat
s_=(tv[:,1]>-1.56)&(tv[:,1]<-1.28);tv[s_,2]=np.maximum(tv[s_,2],.294)
tro=mesh('trousers',Y(tv),tf[:,::-1]);vgroup(tro,'pin',(tv[:,2]>.535).astype(float))
cloth(tro,mass=.4,tens=25,shear=8,bend=30,air=2,q=8,pin='pin',shrink=-.055,dist=.005,selfd=.005)
w=simulate(tro,60,'trousers');tro.modifiers.clear();setco(tro,w);collider(tro,.005,14);out['tro_v'],out['tro_f']=w*[1,-1,1],tf
# tunic: loose, sleeves pushed up above the elbow, skirt over the lap
h=.0112;lo=V(-.44,-1.70,.24);hi=V(.44,-1.05,1.12);P=grid(lo,hi,h);Pm=P.copy();Pm[...,0]=np.abs(Pm[...,0])
sle=SHO+(EL-SHO)*1.0
D=torso(P,.024);D=smin(D,ell(P,WAIST+V(0,0,.10),(.178,.150,.10)),.06);D=smin(D,cone(Pm,SHO,sle,.074,.070),.04)
D=smin(D,cone(P,V(0,-1.43,.52),V(0,-1.405,.36),.170,.245,((0,1,0),.74)),.05);D=np.minimum(D,D)
und=smin(smin(cone(Pm,HIPJ,KNEE,.128,.108),ell(P,PEL,(.212,.168,.17)),.05),1e3+0*D,.01);D=np.minimum(D,D);D=smin(D,und,.03) 
ua=(EL-SHO)/UA
def ku(v):
    m=np.abs(v)*[1,0,0]+v*[0,1,1];t=(m-SHO)@ua;near=np.linalg.norm(m-(SHO+np.clip(t,0,UA)[:,None]*ua),axis=1)
    sleeve=(t<.215)|(near>.11);neck=~((np.hypot(v[:,0],v[:,1]-NECK[1]+.008)<.100)&((v-NECK)@V(0,.42,.91)>.004))
    skirt=(v[:,1]<-1.17-.03*np.cos(v[:,0]*14))&(v[:,2]>np.where(v[:,1]<-1.285,.325,.395))
    return sleeve&neck&(skirt|(v[:,2]>.62))
uv_,uf=shell(D,lo,h,ku,6);print('tunic',len(uv_),'trousers',len(tv))
out['tun0']=uv_;tun=mesh('tunic',Y(uv_),uf[:,::-1])
m=np.abs(uv_)*[1,0,0]+uv_*[0,1,1];uv_=bs2(uv_,uf);nk=(np.hypot(uv_[:,0],uv_[:,1]-NECK[1]+.008)<.112)&((uv_-NECK)@V(0,.42,.91)>-.004)
waist=np.abs(uv_[:,2]-(.545+.0*uv_[:,1]))<.010
vgroup(tun,'pin',(nk|waist).astype(float))
# waist is drawn in by the sash: pull pinned waist verts toward the body
cw=np.stack([0*uv_[:,0],0*uv_[:,0]-1.435,uv_[:,2]],1);z_=np.exp(-((uv_[:,2]-.545)/.045)**2)[:,None];uv2=uv_-(uv_-cw)*z_*.10;uv2[:,2]=np.where(uv_[:,2]>.545,uv2[:,2],uv2[:,2])
setco(tun,Y(uv2))
cloth(tun,mass=.36,tens=25,shear=8,bend=28,air=2,q=9,pin='pin',shrink=-.075,dist=.005,selfd=.005)
w=simulate(tun,75,'tunic');tun.modifiers.clear();setco(tun,w);collider(tun,.004,14);out['tun_v'],out['tun_f']=w*[1,-1,1],uf
# kerchief: cloth over the skull, pinned along its band
hb=mesh('hd',Y(out['head_v']),out['head_f'][:,::-1]);collider(hb,.002,20)
def bsmooth(v,f,it=14,also=2):
    e=np.concatenate([np.sort(f[:,[i,(i+1)%4]],1) for i in range(4)]);u,c=np.unique(e,axis=0,return_counts=True);e=u[c==1];nb=np.bincount(e.ravel(),minlength=len(v));v=v.copy()
    for _ in range(it):
        t=np.stack([np.bincount(e[:,0],v[e[:,1],k],len(v))+np.bincount(e[:,1],v[e[:,0],k],len(v)) for k in range(3)],1);m=nb>=2;v[m]+=.6*(t[m]/nb[m][:,None]-v[m])
    return v
kv=bsmooth(kv,kf,25);kv=smoothv(kv,kf,3,.4);K=C_+R@V(0,-.108,-.058);nk_=None
lv=(kv-C_)@R;edge=lv[:,2]-(.018+.60*lv[:,1]);out['K']=K
c0=np.array([0,-.02,.03]);nv_=lv-c0;nv_/=np.linalg.norm(nv_,axis=1,keepdims=True)
kl=(K-C_)@R;dk=np.linalg.norm(lv-kl,axis=1);ax_=c0-kl;ax_/=np.linalg.norm(ax_);x1=np.cross(ax_,[1,0,0]);x1/=np.linalg.norm(x1);x2=np.cross(ax_,x1);an_=np.arctan2((lv-kl)@x2,(lv-kl)@x1)
rid=lambda n,ph,p:(np.maximum(np.cos(an_*n+ph),0)**p)
fo=(.0050*rid(5,.6,2.2)+.0036*rid(8,2.1,2.5)+.0024*rid(13,.3,2))*np.exp(-((dk-.055)/.085)**2)*np.clip(dk/.03,0,1)
fo+=.0016*np.sin(lv[:,0]*46+lv[:,1]*22+2*np.sin(lv[:,2]*30))*np.clip(edge/.05,0,1)                                 # slack over the crown
fo+=.0030*np.exp(-((edge-.010)/.008)**2)-.0020*np.exp(-((edge-.026)/.006)**2)                                      # turned hem band
kv=kv+(nv_*(fo+.001)[:,None])@R.T
out['ker_v'],out['ker_f']=kv,kf
ker=mesh('ker',Y(kv),kf[:,::-1])
np.savez(ROOT+'/blender/rower1.npz',EL=EL,WR=WR,G=G,**out);save('rower1')
bod.hide_render=True;studio((900,900))
for n,f_,c in(('arm',1,(.42,.25,.17)),('foot',1,(.42,.25,.17))):
    v,f=out[n+'_v'],out[n+'_f'];mesh(n,Y(v),f[:,::-1]).data.materials.append(pbr('s',color=c,rfac=.6));v,f=mir(v,f);mesh(n+'2',Y(v),f[:,::-1]).data.materials.append(pbr('s',color=c,rfac=.6))
hb.data.materials.append(pbr('s',color=(.42,.25,.17),rfac=.6))
for o,c in((tun,(.07,.075,.09)),(tro,(.12,.10,.08)),(ker,(.16,.03,.025))): o.data.materials.append(pbr('c',color=c,rfac=.9));q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=2
ps=[]
for n,l,t,L in(('b',(-.9,3.9,1.5),(0,1.35,.7),70),('s',(-2.8,1.3,1.0),(0,1.2,.65),70),('f',(.9,-1.2,1.1),(0,1.3,.7),60),('h',(.75,1.75,1.25),(.14,.95,.68),75),('h2',(-.1,.35,.75),(.14,.95,.66),75),('hd',(.5,.55,1.1),(0,1.27,1.1),75)):
    p=f'{ROOT}/render/r1_{n}.png';shot(p,l,t,L);ps.append(p)
sheet(ps,ROOT+'/render/r1.png',3)
