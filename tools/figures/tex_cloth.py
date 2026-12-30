"""tex_cloth.py name width_m height_m r,g,b [weave_tile_m] [dirt]  : baked fold normal + AO + scanned linen -> glTF maps"""
import sys,cv2,numpy as np
T='../tex/'
n,wm,hm=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);col=np.array(eval('('+sys.argv[4]+')'),np.float32);tile=float(sys.argv[5]) if len(sys.argv)>5 else .5;dirt=float(sys.argv[6]) if len(sys.argv)>6 else .5
rd=lambda f:cv2.imread(T+f)[...,::-1].astype(np.float32)/255
N=2048;B=cv2.resize(rd(n+'_nraw.png'),(N,N))*2-1;A=cv2.GaussianBlur(cv2.resize(rd(n+'_aoraw.png')[...,0],(N,N),interpolation=cv2.INTER_CUBIC),(0,0),1.6)
def tl(im):
    k=max(8,int(round(tile/wm*N))),max(8,int(round(tile/hm*N)));s=cv2.resize(im,k,interpolation=cv2.INTER_AREA)
    return np.tile(s,(N//k[1]+2,N//k[0]+2)+((1,) if s.ndim==3 else ()))[:N,:N]
W=tl(rd('rough_linen_nor_gl_2k.jpg'))*2-1;D=tl(rd('rough_linen_diff_2k.jpg').mean(-1));H=tl(rd('rough_linen_disp_2k.jpg')[...,0]);R=tl(rd('rough_linen_rough_2k.jpg')[...,0])
B[...,2]=np.maximum(B[...,2],.15);W=W*[1.5,1.5,1]
C=np.stack([B[...,0]/B[...,2]+W[...,0]/np.maximum(W[...,2],.3),B[...,1]/B[...,2]+W[...,1]/np.maximum(W[...,2],.3),np.ones((N,N))],-1);C/=np.linalg.norm(C,axis=-1,keepdims=True)
def fbm(c,seed,o=5):
    r=np.random.default_rng(seed);z=np.zeros((N,N),np.float32);a=1
    for k in range(o): z+=a*cv2.resize(r.random((c*2**k+3,)*2).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC);a*=.55
    return (z-z.mean())/z.std()
f1,f2=fbm(5,1),fbm(22,2);d=(D-D.mean())/(D.std()+1e-6);h=(H-H.mean())/(H.std()+1e-6)
v=1+.045*d+.03*h+.035*f1+.02*f2
try: cm=cv2.resize(rd(n+'_col.png'),(N,N));col=np.where(cm<.04045,cm/12.92,((cm+.055)/1.055)**2.4)
except Exception: col=np.broadcast_to(col,(N,N,3))
c=col*v[...,None];stain=np.clip(f1*.5+f2*.35-.55,0,1)[...,None]*dirt;c=c*(1-stain*np.array([.10,.16,.26]))
try:
    P=cv2.resize(rd(n+'_pos.png'),(N,N));hem=np.clip(1-P[...,0]/.10+.25*f2,0,1)[...,None]*dirt;c=c*(1-hem*np.array([.40,.46,.54]));wet=hem[...,0]
except Exception: wet=0
if n=='figure':      # light barely reaches the inside of the hood
    z_=np.minimum(cv2.resize(rd('figure_pos.png')[...,0],(N,N)),1)      # clipped at 1 m: everything above is 1
    vv=np.linspace(1,0,N)[:,None]; row=(.495-vv)/.49                     # 0 crown .. 1 hem on the inner shroud
    veil=np.clip((.24-row)/.05,0,1)*(row>-.02)*np.ones((N,N))            # the part seen inside the hood
    c=c*(1-veil[...,None]*(1-np.clip(.07+.35*A,0,1)[...,None]));A=np.where(veil>.5,A*.6,np.maximum(A,.42))
c=np.clip(c,0,1);s=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
o=lambda f,a:cv2.imwrite(T+f,(np.clip(a,0,1)*255+.5).astype(np.uint8)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,93])
o(n+'_bc.jpg',s);o(n+'_nor.jpg',C*.5+.5);o(n+'_orm.jpg',np.stack([A,np.clip(.86+.05*(R-R.mean())/R.std()-.03*h-.30*wet,.3,1),np.zeros((N,N))],-1))
