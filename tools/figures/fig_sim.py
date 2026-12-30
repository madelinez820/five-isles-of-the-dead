import sys;sys.path.insert(0,'.')
from lib import *
Q='quick' in sys.argv
BEND=float(sys.argv[-1])
reset();rng=np.random.default_rng(7)
# ---- body, 1.78 m, faces -Y, head bowed, arms folded
h=.008;P=grid((-.36,-.36,-.02),(.36,.26,1.82),h)
d=ell(P,(0,.0,1.30),(.158,.112,.21))                                   # rib cage
d=smin(d,ell(P,(0,-.005,1.07),(.135,.098,.16)),.09)                    # waist
d=smin(d,ell(P,(0,.012,.93),(.168,.118,.13)),.08)                      # pelvis
d=smin(d,cone(P,(-.165,.01,1.435),(.165,.01,1.435),.056,.056),.08)     # shoulder girdle
d=smin(d,cone(P,(0,.012,1.42),(0,-.018,1.585),.066,.056),.05)          # neck
c,s=math.cos(.36),math.sin(.36);R=np.array([[1,0,0],[0,c,-s],[0,s,c]]) # bowed 20 deg
hd=ell(P,(0,-.045,1.672),(.077,.098,.112),R);hd=smin(hd,ell(P,(0,-.088,1.60),(.052,.052,.062),R),.05);d=smin(d,hd,.03)
for sx in(-1,1):
    sh=(sx*.178,.01,1.43);el=(sx*.235,-.035,1.135);wr=(-sx*.035,-.185,1.155+sx*.022);kn=(sx*.083,-.012,.50);hp=(sx*.088,.01,.90);an=(sx*.075,.022,.085)
    a=smin(cone(P,sh,el,.056,.042),cone(P,el,wr,.044,.030),.03);a=smin(a,cone(P,wr,(-sx*.13,-.165,1.165+sx*.022),.033,.022),.02)
    l=smin(cone(P,hp,kn,.082,.054),cone(P,kn,an,.054,.037),.03);l=smin(l,cone(P,an,(sx*.09,-.13,.035),.04,.032),.03)
    d=smin(smin(d,a,.025),l,.05)
v,f=surfnet(d,(-.36,-.36,-.02),h);v=smoothv(v,f,3)
body=mesh('body',v,f);body=decimate(body,9000);collider(body,.006,8)
gr=mesh('ground',[(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[(0,1,2,3)]);collider(gr,.004,30)
sm=lambda x,k=5:np.convolve(np.pad(x,k,mode='edge'),np.ones(2*k+1)/(2*k+1),'valid')
print('body top',v[:,2].max(),len(f))

# ---- 1. shroud : sewn sheet, crown to floor, circumference C(s)
#        z     a     b     cy    (envelope of the starting shape)
prof=np.array([[1.806,.000,.000,-.050],[1.804,.020,.024,-.050],[1.793,.048,.058,-.052],[1.768,.071,.089,-.056],[1.72,.089,.117,-.063],[1.64,.097,.133,-.073],[1.56,.108,.142,-.070],
 [1.50,.165,.140,-.040],[1.45,.235,.140,-.018],[1.36,.268,.172,-.034],[1.24,.290,.222,-.064],[1.10,.290,.228,-.068],[.95,.258,.205,-.050],[.70,.232,.185,-.030],[.35,.222,.180,-.02],[.03,.235,.195,-.02]])
ex=np.array([1,1,1.0,1.0,1.0,1.0,1.05,1.10,1.05,1.07,1.09,1.14,1.30,1.48,1.58,1.62])

exec(open(ROOT+'/blender/mres.py').read())
prof=np.vstack([prof,[.012,.262,.215,-.02],[.010,.315,.262,-.02],[.010,.345,.295,-.02]]);ex=np.r_[ex,1.6,1.45,1.38]      # hem runs out on the floor
seg=np.linalg.norm(np.diff(prof[:,[0,1]],axis=0),axis=1);S=np.r_[0,np.cumsum(seg)]
def start(nu,nv):
    ss_=np.linspace(.010,S[-1],nv);I=lambda c:np.interp(ss_,S,c);k=max(1,int(nv/36))
    z,a,b,cy,e=[sm(I(c),k) for c in(*prof.T,ex)];z[0]=1.8055
    u=np.linspace(0,2*np.pi,nu,endpoint=False);dr=np.linspace(0,1,nv)[:,None]
    hs=[(5,.9,.3),(8,1.,1.9),(11,.75,4.),(3,.4,5.1)]                      # few, uneven pleats
    W=sum(A*np.cos(n*u[None]+ph+.9*np.sin(ph*3+dr*2.4)) for n,A,ph in hs);W/=np.abs(W).max()
    X=np.zeros((nv,nu,3));per=lambda p:np.linalg.norm(p-np.roll(p,1,0),axis=1).sum()
    for i in range(nv):
        ring=lambda m:np.stack([a[i]*(1+m*W[i])*np.cos(u),cy[i]+b[i]*(1+m*W[i])*np.sin(u)],1);lo,hi=0,.42;t=per(ring(0))*e[i]
        for _ in range(16):
            m=(lo+hi)/2
            if per(ring(m))<t: lo=m
            else: hi=m
        X[i,:,:2]=ring(lo)
    X[...,2]=z[:,None];return X,z,cy
def push(X,m):
    for _ in range(70):
        g=(X-np.array((-.36,-.36,-.02)))/h;i=np.clip(g.astype(int),0,np.array(d.shape)-2);bad=d[i[...,0],i[...,1],i[...,2]]<m
        if not bad.any(): break
        r=X-np.stack([0*X[...,0],np.interp(X[...,2],zz,cyz),X[...,2]],-1);r/=np.linalg.norm(r,axis=-1,keepdims=True)+1e-9;X=X+r*(bad*.004)[...,None]
    return X
nu,nv=96,84;X,z,cy=start(nu,nv);zz=z[::-1];cyz=cy[::-1];X=push(X,.018)
def grow(X,sx,sz):    # longer/wider cloth than the starting shape
    c=np.stack([0*X[...,0],np.interp(X[...,2],zz,cyz)],-1);Y_=X.copy();Y_[...,:2]=c+(X[...,:2]-c)*sx;Y_[...,2]=1.8055-(1.8055-X[...,2])*sz;return Y_
low_=np.clip((1.45-X[...,2:3])/1.0,0,1);R1=grow(X,1+.05*low_[...,0:1],1.035)
R1[:2]=X[:2]
pin=np.zeros((nv,nu));pin[:2]=1
A=run('shroud coarse',X,R1,pin,True,65,BEND,20,7,3,.008,selfc=False)
X=refine('shroud',A,pin,True,24,BEND*1.3,.007);nu,nv=X.shape[1],X.shape[0]
F=gridf(nv,nu,True);id_=np.arange(nu*nv).reshape(nv,nu)
F=np.r_[F,[list(id_[0,k:k+2])+[id_[0,-1-k-1+0],id_[0,-1-k]] for k in range(0,nu//2-1)]]
v1=X.reshape(-1,3);print('zmin',v1[:,2].min(),'hem max',X[-1,:,2].max(),flush=True)
np.savez(ROOT+'/blender/fig1.npz',v1=v1,nu=nu,nv=nv,F=F,bv=v,bf=f)
sh=mesh('shroud',v1,F);sm=lambda x,k=5:np.convolve(np.pad(x,k,mode='edge'),np.ones(2*k+1)/(2*k+1),'valid')
np.savez(ROOT+'/blender/fig1c.npz',A=A,BEND=BEND)
exec(open(ROOT+'/blender/fig_mantle.py').read())
