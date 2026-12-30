import sys;sys.path.insert(0,'.')
from lib import *;from hull import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
Q='quick' in sys.argv
reset();rng=np.random.default_rng(11)
T=ROOT+'/tex/'
Y=lambda p:np.stack([p[...,0],-p[...,1],p[...,2]],-1)     # (x,forward,z) -> blender
class Acc:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.n=0
    def add(s,v,f,uv):       # uv per loop list aligned with f
        s.v.append(np.asarray(v,float));s.f+= [tuple(int(i)+s.n for i in q) for q in f];s.uv+=[np.asarray(x,float) for x in uv];s.n+=len(v)
    def ob(s,name,mat,smooth=True):
        # fix winding by volume sign per add is caller's job
        o=mesh(name,np.concatenate(s.v),s.f,np.concatenate(s.uv),smooth,mat);return o
def orient(v,f,uv):
    v=np.asarray(v);vol=0
    for q in f:
        for k in range(1,len(q)-1): vol+=np.dot(v[q[0]],np.cross(v[q[k]],v[q[k+1]]))
    if vol<0: return [q[::-1] for q in f],[np.asarray(u)[::-1] for u in uv]
    return f,uv
def plank_uv(k): return .115+.1115*(k%8)
def loft(A,sec,uvw=None,closed=True,caps=True,along=None,w=None):
    """sec: (n,m,3) ring sections; wood uv: v along the length, u around the section inside one scan plank"""
    n,m,_=sec.shape;v=sec.reshape(-1,3);f=[];uv=[]
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(sec.mean(1),axis=0),axis=1))]/2.+rng.random()
    per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(sec[n//2],-1,0)-sec[n//2],axis=1))]/2.
    c=plank_uv(rng.integers(8));pu=per-per[-1]/2;
    if per[-1]>.092: pu=pu*(.092/per[-1]) if per[-1]>.2 else (np.abs((pu/.092*2+1)%4-2)-1)*.046
    pu=pu+c
    for i in range(n-1):
        for j in range(m if closed else m-1):
            j2=(j+1)%m;f.append((i*m+j,i*m+j2,(i+1)*m+j2,(i+1)*m+j));uv.append([(pu[j],L[i]),(pu[j+1],L[i]),(pu[j+1],L[i+1]),(pu[j],L[i+1])])
    if caps:
        for i in(0,n-1):
            q=[i*m+j for j in range(m)];
            if i: pass
            else: q=q[::-1]
            f.append(tuple(q));ctr=sec[i].mean(0);e1=sec[i][1]-sec[i][0];e1/=np.linalg.norm(e1)+1e-9
            nn=np.cross(e1,sec[i][2]-sec[i][0]);nn/=np.linalg.norm(nn)+1e-9;e2=np.cross(nn,e1)
            uv.append([(c+((v[k]-ctr)@e1)/2.2,L[i]+((v[k]-ctr)@e2)/2.2) for k in q])
    f,uv=orient(v,f,uv);A.add(v,f,uv)
def rsec(hw,hh,b=.004):   # bevelled rectangle, 8 points
    return np.array([[-hw+b,-hh],[hw-b,-hh],[hw,-hh+b],[hw,hh-b],[hw-b,hh],[-hw+b,hh],[-hw,hh-b],[-hw,-hh+b]])
def sweep(A,path,ex,ey,hw,hh,b=.004):
    r=rsec(hw,hh,b);path=np.asarray(path,float);ex=np.broadcast_to(ex,path.shape);ey=np.broadcast_to(ey,path.shape)
    loft(A,path[:,None]+r[None,:,:1]*ex[:,None]+r[None,:,1:]*ey[:,None])
def jit(p,a=.0015): return p+rng.normal(0,a,p.shape)

# ---------------- hull planks (outer skin has its own painted atlas) ----------------
OUT=Acc();IN=Acc();n=45
sv=np.sin(np.linspace(-1,1,n)*math.pi/2*.92)/math.sin(math.pi/2*.92)
for j in range(NS):
    t0,t1=strake(j);tv=np.linspace(t0,t1,4)
    s,t=np.meshgrid(sv,tv,indexing='ij');p=pt(s,t);nn=nrm(s,t)
    lap=np.interp(tv,[t0,t1],[TH*1.02 if j else 0,0])[None,:,None]
    wob=.0016*np.sin(s*7+j*1.7)[...,None]
    o=p+nn*(lap+wob);i_=o-nn*TH
    for side in(1,-1):
        M=np.array([side,1,1]);O=Y(o*M);I=Y(i_*M);m=len(tv)
        f=[];uv=[]
        for a in range(n-1):
            fore=1 if (sv[a]+sv[a+1])/2>0 else 0;row=2*j+fore;y0=(row+.04)/14;y1=(row+.96)/14
            U=[abs(sv[k])*2.3/HALF for k in(a,a+1)]
            for b in range(m-1):
                va,vb=[y0+(y1-y0)*(tv[k]-t0)/(t1-t0) for k in(b,b+1)]
                f.append((a*m+b,(a+1)*m+b,(a+1)*m+b+1,a*m+b+1));uv.append([(U[0],va),(U[1],va),(U[1],vb),(U[0],vb)])
            # lower rim (thickness) shares the worn edge pixels
            ba,bb=n*m+a,n*m+a+1
            f.append((ba,bb,(a+1)*m,a*m));uv.append([(U[0],y0),(U[1],y0),(U[1],y0+.004),(U[0],y0+.004)])
        v=np.r_[O.reshape(-1,3),I[:,0]]
        q=f[0];nq=np.cross(v[q[1]]-v[q[0]],v[q[2]]-v[q[0]]);want=(nn[0,0]*M)*[1,-1,1]
        qq=f[(n//2)*(m)];nq=np.cross(v[qq[1]]-v[qq[0]],v[qq[2]]-v[qq[0]]);want=(nn[n//2,1]*M)*[1,-1,1]
        if nq@want<0: f=[x[::-1] for x in f];uv=[x[::-1] for x in uv]
        OUT.add(v,f,uv)
        c=plank_uv(j*3+side);off=rng.random();f=[];uv=[]
        for a in range(n-1):
            for b in range(m-1):
                f.append((a*m+b,(a+1)*m+b,(a+1)*m+b+1,a*m+b+1))
                l0,l1=p[a,1,1]/2+off,p[a+1,1,1]/2+off;u0,u1=c-.044+.088*b/(m-1),c-.044+.088*(b+1)/(m-1)
                uv.append([(u0,l0),(u0,l1),(u1,l1),(u1,l0)])
        v=I.reshape(-1,3);qq=f[(n//2)*(m-1)+1];nq=np.cross(v[qq[1]]-v[qq[0]],v[qq[2]]-v[qq[0]])
        if nq@want>0: f=[x[::-1] for x in f];uv=[x[::-1] for x in uv]
        IN.add(v,f,uv)
# ---------------- frame: ribs, keel, posts, gunwales, floor, thwarts ----------------
W=Acc();up=V(0,0,1)
ribs=np.arange(-1.92,1.95,.29)
for fr in ribs:
    tt=np.r_[np.linspace(.03,1,13)]
    # constant forward position: solve s for each t
    P=[];N=[]
    for t in tt:
        L=(F_(1.,t) if fr>0 else -F_(-1.,t));s=fr/L
        if abs(s)>.93: continue
        P.append(pt(s,t));N.append(nrm(s,t))
    P=np.array(P);N=np.array(N);N[:,1]=0;N/=np.linalg.norm(N,axis=1,keepdims=True)
    P=P-N*(TH+.009)
    full=np.r_[P[::-1]*[-1,1,1],P];nf=np.r_[N[::-1]*[-1,1,1],N]
    sweep(W,Y(jit(full,.0008)),V(0,1,0),Y(nf),.012,.009,.003)
sp=np.linspace(-1,1,41)
k=pt(sp,0.);k[:,0]=0;k[:,2]-=.018;sweep(W,Y(k),V(1,0,0),up,.021,.030,.005)
for s in(1,-1):   # stem and stern post, raked, standing proud of the sheer
    tt=np.linspace(-.02,1.10,16);P=pt(float(s),np.clip(tt,0,1));P[:,1]=F_(float(s),np.clip(tt,0,1.1))+s*.012;P[:,0]=0
    P[:,2]=np.where(tt>1,P[:,2]+(tt-1)*.62,P[:,2]);P[0,2]-=.02
    d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);ey=np.stack([0*d[:,0],d[:,2],-d[:,1]],1)
    sweep(W,Y(P),V(1,0,0),Y(ey),.022,.040,.006)
s=np.linspace(-.997,.997,61)
for side in(1,-1):
    M=np.array([side,1,1]);P=pt(s,1.);N=nrm(s,1.);N[:,2]=0;N/=np.linalg.norm(N,axis=1,keepdims=True)
    sweep(W,Y((P+N*.013-V(0,0,.024))*M),Y(N*M),up,.013,.019,.005)      # rubbing strake
    sweep(W,Y((P-N*.026-V(0,0,.030))*M),Y(N*M),up,.011,.022,.004)      # inwale
    sweep(W,Y(jit((P-N*.004+V(0,0,.008))*M,.0006)),Y(N*M),up,.036,.009,.004)  # capping
for q in range(-1,8):                                                      # floor boards, top at z=0
    x0=(q-3)*.139;hw=.0672;fs=np.linspace(-2.1,2.05,120);ok=[f for f in fs if inner_x(f,.012)>abs(x0)+hw+.004]
    if len(ok)<10: continue
    fs=np.linspace(min(ok)+rng.random()*.03,max(ok)-rng.random()*.03,16);P=np.stack([np.full(16,x0),fs,np.full(16,.023)],1)
    sweep(W,Y(jit(P,.0012)),V(1,0,0),up,hw,.011,.0035)
def cross(f,z,hw,hh,over=None,trim=.004):
    X=over or min(inner_x(f+d,z-hh) for d in(-hw,hw))-trim;P=np.stack([np.linspace(-X,X,9),np.full(9,f),np.full(9,z)],1);P[:,2]-=.004*np.cos(np.linspace(-1.5,1.5,9))
    sweep(W,Y(P),V(0,1,0),up,hw,hh,.005);return X
SEAT_F,SEAT_Z=-1.42,.285
cross(SEAT_F,SEAT_Z-.015,.125,.015);cross(-2.0+.12,.29,.10,.014);cross(1.62,.33,.09,.014)
cross(-.655,.054,.030,.020)                                              # foot stretcher
for x in(-.24,.24):                                                     # thwart posts
    P=np.array([[x,SEAT_F,z] for z in np.linspace(.03,SEAT_Z-.03,3)]);sweep(W,Y(P),V(1,0,0),V(0,1,0),.02,.02,.003)
for side in(1,-1):                                                      # seat risers along the ribs
    fs=np.linspace(-2.02,-.55,14);P=np.array([[side*(inner_x(f,.235)-.026),f,.235] for f in fs]);sweep(W,Y(P),V(1,0,0),up,.009,.024,.003)
for sg in(1,-1):                                                        # breasthooks close both ends
    e=float(F_(float(sg),1.));fs=np.linspace(e-sg*.02,e-sg*.30,8);sec=[]
    for f in fs:
        q_=sheer_f(f);hw_=max(q_[0]-.02,.012);sec.append(np.stack([rsec(hw_,.010,.003)[:,0],np.full(8,f),rsec(hw_,.010,.003)[:,1]+q_[2]-.006],1))
    loft(W,Y(np.array(sec)))
bear=[]
for f in(.52,1.42):
    sx=sheer_f(f);z=sx[2]+.017+.024;X=sx[0]+.035;P=np.stack([np.linspace(-X,X,7),np.full(7,f),np.full(7,z)],1);sweep(W,Y(P),V(0,1,0),up,.038,.024,.006);bear.append((f,z+.024))
LOCK=(-.86,)
IR=Acc()
def tube(A,P,r,m=8):
    P=np.asarray(P,float);d=np.gradient(P,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
    ref=V(0,0,1) if abs(d[0][2])<.8 else V(1,0,0);e1=np.cross(d,ref);e1/=np.linalg.norm(e1,axis=1,keepdims=True)+1e-9;e2=np.cross(d,e1)
    a=np.arange(m)*2*np.pi/m;loft(A,P[:,None]+r*(np.cos(a)[None,:,None]*e1[:,None]+np.sin(a)[None,:,None]*e2[:,None]))
locks=[]
for side in(1,-1):
    sx=sheer_f(LOCK[0]);b=sx*[side,1,1]+V(0,0,.032)
    sweep(W,Y(np.array([b+V(0,d,0) for d in np.linspace(-.13,.13,5)])),V(1,0,0),up,.030,.016,.006)
    top=b[2]+.016
    for d in(-.034,.034): tube(W,Y(np.array([[b[0],b[1]+d*(1+.12*q),top-.02+q*.05] for q in range(4)])),.0105)
    locks.append((b[0],b[1],top+.032))
print('LOCKS (x,f,z)',locks,'BEAR',bear,'SEAT',SEAT_F,SEAT_Z,'inner x at seat',inner_x(SEAT_F,SEAT_Z))
# iron: mooring ring + bolts, coiled painter in the stern sheets
a=np.linspace(0,2*np.pi,17)
fs_=float(F_(1.,.84))+.012+.040;zz_=float(pt(1.,.84)[2])
tube(IR,Y(np.array([[0,fs_-.02,zz_],[0,fs_+.012,zz_],[0,fs_+.024,zz_]])),.008,6);tube(IR,Y(np.stack([.032*np.cos(a),fs_+.016+.012*np.sin(a),zz_-.030+.032*np.sin(a)],1)),.0048,6)
ROPE=Acc();th=np.linspace(0,2*np.pi*4.6,120);rr=.15-.012*th/6.28+.004*np.sin(th*3);tube(ROPE,Y(np.stack([.02+rr*np.cos(th),-1.86+.0+rr*np.sin(th)*.75,.318+.011*(th/6.28)*.8+.004*np.sin(th*2.3)],1)),.0095,6)
# clench nails along the laps
RV=[];RF=[]
for fr in ribs:
    for j in range(1,NS):
        t=j/NS+.012;L=(F_(1.,t) if fr>0 else -F_(-1.,t));s_=fr/L
        p=pt(s_,t)+nrm(s_,t)*(TH+.0006);nn=nrm(s_,t)
        for side in(1,-1):
            c=p*[side,1,1];k=nn*[side,1,1];e1=np.cross(k,V(0,0,1));e1/=np.linalg.norm(e1);e2=np.cross(k,e1);b=len(RV)
            RV+= [c+.0052*(math.cos(q)*e1+math.sin(q)*e2) for q in np.arange(5)*1.2566]+[c+k*.0022]
            for q in range(5):
                tri=(b+q,b+(q+1)%5,b+5);A_=np.array([RV[i] for i in tri]);RF.append(tri if np.cross(A_[1]-A_[0],A_[2]-A_[0])@k<0 else tri[::-1])  # Y() mirrors
fs=np.linspace(-2.12,2.08,40);bx=np.array([inner_x(f,.006)+.008 for f in fs]);bv=np.concatenate([np.stack([k*bx,fs,np.full(40,.006)],1) for k in(-1,1)])
BG=(bv,[(i,i+1,41+i,40+i) for i in range(39)])
mhull=pbr('hull_paint',T+'hull_bc.jpg',T+'hull_nor.jpg',orm=T+'hull_orm.jpg',vcol=True)
mwood=pbr('old_wood',T+'wood_bc.jpg',T+'weathered_planks_nor_gl_2k.jpg',orm=T+'wood_orm.jpg',vcol=True)
import bmesh
hull=OUT.ob('hull_outer',mhull);inner=IN.ob('hull_inner',mwood);frame=W.ob('frame',mwood)
ring=IR.ob('iron',mwood);rope=ROPE.ob('rope',mwood)
bilge=mesh('bilge',Y(BG[0]),BG[1],BG[0][:,:2]*.05+.115,False,mwood)
if bilge.data.polygons[5].normal.z<0: bilge.data.flip_normals()
rv=Y(np.array(RV));riv=mesh('nails',rv,RF,np.tile([[.115,.3]],(len(rv),1))+rv[:,1:]*.02,True,mwood)
for o,col in((hull,(1,1,1)),(inner,(.62,.60,.56)),(frame,(1.,.96,.88)),(ring,(.35,.27,.22)),(bilge,(.16,.15,.14)),(rope,(2.2,1.9,1.4)),(riv,(.45,.36,.30))):
    c=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',np.tile([*col,1],(len(o.data.vertices),1)).astype(np.float32).ravel())
    if o in(frame,): o.data.set_sharp_from_angle(angle=.9)
wood=[hull,inner,frame,ring,rope,riv,bilge]
print('boat tris',{o.name:tris(o) for o in wood},sum(map(tris,wood)))

# ---------------- coffin + pall (real cloth) ----------------
(f0,z0),(f1,z1)=bear;sl=(z1-z0)/(f1-f0);zb=lambda f:z0+(f-f0)*sl+.002
CF=[.12,.60,2.02];hwid=[.225,.285,.165];cs=[]
for f,w in zip(np.r_[.12,.36,.60,1.1,1.6,2.02],[.225,.262,.285,.240,.200,.165]):
    z=zb(f);cs.append([(-w*.92,f,z),(w*.92,f,z),(w,f,z+.02),(w,f,z+.255),(w+.012,f,z+.262),(w+.012,f,z+.285),(w*.55,f,z+.335),(-w*.55,f,z+.335),(-w-.012,f,z+.285),(-w-.012,f,z+.262),(-w,f,z+.255),(-w,f,z+.02)])
C=Acc();loft(C,Y(np.array(cs)));coffin=C.ob('coffin',mwood,False)
c=coffin.data.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',np.tile([.55,.42,.34,1],(len(coffin.data.vertices),1)).astype(np.float32).ravel())
wood.append(coffin)
def dup(o,name): 
    d=o.copy();d.data=o.data.copy();d.name=name;bpy.context.collection.objects.link(d);d.hide_render=True;return d
s,t=np.meshgrid(np.linspace(-1,1,60),np.linspace(0,1,12),indexing='ij');cols=[collider(dup(coffin,'c1'),.006,14),collider(dup(frame,'c2'),.006,14)]
for side in(1,-1):
    p=(pt(s,t)+nrm(s,t)*.016)*[side,1,1];i=np.arange(720).reshape(60,12);cols.append(collider(mesh('c3',Y(p.reshape(-1,3)),np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)),.006,14));cols[-1].hide_render=True
LX,LF=1.66,2.50;nx,ny=(70,112) if Q else (112,180)
gx,gf=np.meshgrid(np.linspace(-LX/2,LX/2,nx),np.linspace(0,LF,ny),indexing='xy')
fc=1.02;x=gx+.02;f=gf-LF/2+fc;z=np.interp(f,[-1,3],[zb(-1)+.37,zb(3)+.37])+.02
# laid by hand: slightly skewed, with a few slack ridges
z=z+.010*np.sin(x*9+f*2.)+.008*np.sin(f*11+x*3);sk=.045;x2=x+sk*(f-fc);pv=np.stack([x2,f,z],-1)
i=np.arange(nx*ny).reshape(ny,nx);Fc=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)[:,::-1]
pall=mesh('pall',Y(pv).reshape(-1,3),Fc,np.stack([gx/LX+.5,gf/LF],-1).reshape(-1,2))
cloth(pall,mass=.38,tens=30,shear=6,bend=6,air=1.,q=7,pin=None,dist=.006,selfd=.006)
vp=np.load(ROOT+'/blender/pall.npz')['v'] if 'reuse' in sys.argv else simulate(pall,70 if Q else 120,'pall');pall.modifiers.clear();setco(pall,vp)
for o in cols: bpy.data.objects.remove(o)
np.savez(ROOT+'/blender/pall.npz',v=vp,F=Fc,nx=nx,ny=ny)
save('boat1')
studio((1000,700),water=True)
pall.data.materials.append(pbr('w',color=(.72,.68,.6),rfac=.9))
ps=[]
for n_,l,tg in(('a',(-3.6,4.2,1.7),(0,0,.3)),('b',(0,5.5,2.0),(0,0,.3)),('c',(5,0,.8),(0,0,.3)),('d',(-1.4,2.3,2.2),(0,-.3,.2)),('e',(3.0,-4.2,1.0),(0,-.3,.3)),('f',(-1.8,2.2,.55),(-.5,0,.2))):
    p=f'{ROOT}/render/b1_{n_}.png';shot(p,l,tg,45);ps.append(p)
sheet(ps,ROOT+'/render/b1.png',3)
