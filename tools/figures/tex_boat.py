import sys;sys.path.insert(0,'.')
import numpy as np,cv2
from hull import *
T='../tex/'
rng=np.random.default_rng(3);N=2048;ROWS=14;rh=N/ROWS
rd=lambda n:cv2.imread(T+n)[...,::-1].astype(np.float32)/255
D=rd('wood_peeling_paint_weathered_diff_2k.jpg');Nn=rd('wood_peeling_paint_weathered_nor_gl_2k.jpg');R=rd('wood_peeling_paint_weathered_rough_2k.jpg')[...,0]
def fbm(h,w,cells,oct=5,seed=0,asp=1):
    r=np.random.default_rng(seed);o=np.zeros((h,w),np.float32);a=1
    for k in range(oct):
        c=cells*2**k;g=r.random((max(2,int(c*h/w*asp))+3,c+3)).astype(np.float32)
        o+=a*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC);a*=.55
    return (o-o.mean())/o.std()
bc=np.zeros((N,N,3),np.float32);nr=np.zeros_like(bc);ro=np.zeros((N,N),np.float32);ao=np.ones((N,N),np.float32)
for row in range(ROWS):
    y0,y1=int(round(row*rh)),int(round((row+1)*rh));h=y1-y0
    j=row//2;fore=row%2;t0,t1=strake(j)
    v=(np.arange(h)+.5)/h;v=np.clip((v-.04)/.92,0,1)      # row bottom = lower edge
    al=(np.arange(N)+.5)/N*HALF;s=np.clip(al/2.3,0,1)*(1 if fore else -1)
    p=pt(s[None],(t0+(t1-t0)*v)[:,None]);z=p[...,2].astype(np.float32)
    # sample scan: 0.76 m tile, grain along u
    ppm=2048/.76;ox,oy=rng.integers(0,2048,2)
    mx=((al*ppm+ox)[None].repeat(h,0)%2048).astype(np.float32);my=((oy+(1-v)[:,None]*(.14*ppm)).repeat(N,1)%2048).astype(np.float32)
    f=N/HALF/ppm
    src=lambda A:cv2.remap(cv2.GaussianBlur(A,(0,0),.5/f*.8),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    d,n,r=src(D),src(Nn),src(R)
    lum=d.mean(-1);bare=np.clip(((d[...,0]-d[...,2])-.10)/.14,0,1)
    n1=fbm(h,N,20,seed=row,asp=3);n2=fbm(h,N,90,4,seed=row+50,asp=2);n3=fbm(h,N,5,4,seed=row+90,asp=4)
    # paint: near black blue-green, faded blue sheer strake (Berlin/Leipzig versions)
    pc=np.array([.013,.022,.027]) if j<NS-1 else np.array([.022,.048,.092])
    lin=lambda c:np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
    g=np.clip(lum/.22,.35,2.2)[...,None]
    paint=pc*(.55+.6*g)*(1+.16*n3+.10*n1)[...,None]
    chalk=np.clip(.25*n3+.15*n1,0,.5)[...,None];paint=paint*(1-chalk*.5)+np.array([.06,.07,.075])*chalk*.5
    wood=lin(d)*np.array([.62,.68,.78])*1.0;wood=wood.mean(-1,keepdims=True)*np.array([1.18,1.0,.80])*.9
    edge=np.exp(-v/.05)[:,None]*1.25+np.exp(-(1-v)/.03)[:,None]*(.9 if j==NS-1 else .15)
    w=np.clip(bare*np.clip(.62+.5*n3,.12,1)+np.clip(edge+.42*n1+.35*n2-.62,0,1),0,1)
    if j==NS-1: w=np.clip(w+np.clip(.5*n1+.35*n2-.75,0,1)*.7,0,1)
    col=paint*(1-w[...,None])+wood*w[...,None]
    rough=.50*(1-w)+.84*w+.10*(r-.6)+.03*n1
    # waterline: wet, darker, a green-brown growth and a pale dry salt line above
    wl=.045+.014*n3+.007*n1
    wet=1/(1+np.exp((z-wl)/.007));splash=np.clip(1-(z-wl)/.12,0,1)*np.clip(.5*n1+.4*n2-.1,0,1)*(1-wet)
    alg=np.clip(1-np.abs(z-.005)/.055,0,1)*np.clip(.55+.4*n1+.25*n2,0,1)
    salt=np.exp(-((z-wl-.022)/.010)**2)*np.clip(.35+.4*n1+.3*n2,0,1)
    col=col*(1-alg[...,None]*.7)+np.array([.030,.040,.018])*alg[...,None]*.7
    col=col*(1-.30*salt[...,None])+np.array([.24,.24,.22])*.30*salt[...,None]
    col*=(1-.45*wet-.30*splash)[...,None]
    rough=rough*(1-wet)+.20*wet+.06*wet*n1.clip(-1,1);rough=rough*(1-.6*splash)+.26*.6*splash
    drip=0
    A=1-.55*np.exp(-(1-v)/.05)[:,None]*(j<NS-1)
    en=lambda c:np.where(c<.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)
    s_=slice(N-y1,N-y0)
    bc[s_]=en(np.clip(col,0,1))[::-1];ro[s_]=np.clip(rough,.12,.95)[::-1];ao[s_]=np.broadcast_to(A,(h,N))[::-1]
    nn=(n*2-1);nn[...,:2]*=(1-.45*wet)[...,None];nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
    nr[s_]=(nn[::1]*.5+.5)[::-1]
o=lambda n,a:cv2.imwrite(T+n,(np.clip(a,0,1)*255+.5).astype(np.uint8)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,93])
o('hull_bc.jpg',bc);o('hull_nor.jpg',nr);o('hull_orm.jpg',np.stack([ao,ro,np.zeros_like(ro)],-1))
# old bare/dark interior wood: scan recoloured, kept as a tile
W=rd('weathered_planks_diff_2k.jpg');lw=((W+.055)/1.055)**2.4;m=lw.mean(-1,keepdims=True)
lw=(lw*.55+m*np.array([1.12,1,.84])*.45)*1.15;n=fbm(N,N,6,5,seed=9)[...,None];lw*=1+.10*n
o('wood_bc.jpg',np.where(lw<.0031308,lw*12.92,1.055*lw**(1/2.4)-.055))
r=rd('weathered_planks_rough_2k.jpg')[...,0];a=rd('weathered_planks_ao_2k.jpg')[...,0]
o('wood_orm.jpg',np.stack([a,np.clip(r*.75+.2,0,.95),np.zeros_like(r)],-1))
# petal / leaf atlas 1024: left half petal, right half leaf (u across, v base->tip)
K=1024;pl=np.zeros((K,K,3),np.float32);pr=np.zeros((K,K),np.float32);yy,xx=np.mgrid[0:K,0:K]/K;vv=1-yy
u=np.where(xx<.5,xx*4-1,(xx-.5)*4-1);nz=fbm(K,K,24,5,seed=4);nf=fbm(K,K,6,4,seed=6)
vein=np.abs(np.sin(u*(14+4*vv)*1.6+nz*.35))**.5
pe=np.array([.36,.018,.016])*(.45+.75*vv**.8)[...,None]*(.80+.25*vein+.06*nz)[...,None];pe=pe*(1-np.exp(-vv/.08))[...,None]+np.array([.10,.06,.01])*np.exp(-vv/.08)[...,None]
pe*=(1-.35*np.clip((np.abs(u)-.72)/.28,0,1)*np.clip(.5+nz*.5,0,1))[...,None]
mid=np.exp(-(u/.05)**2);sv=np.clip(1-np.abs(((vv*7-np.abs(u)*2.2)%1)-.5)*9,0,1)
le=np.array([.018,.042,.014])*(.75+.18*nf+.10*nz)[...,None]*(1+.9*mid+.35*sv)[...,None]
le=le+np.array([.05,.028,.006])*np.clip((np.abs(u)-.75)*3+nz*.2-.2,0,1)[...,None]*.5
c=np.where((xx<.5)[...,None],pe,le);o('flora_bc.jpg',np.where(c<.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055))
H=np.where(xx<.5,vein*.35+nz*.06,mid*1.0+sv*.35+nz*.08).astype(np.float32);H=cv2.GaussianBlur(H,(0,0),1.5)
gx=cv2.Sobel(H,5,1,0)*1.0;gy=cv2.Sobel(H,5,0,1)*1.0;nn=np.stack([-gx,gy,np.ones_like(gx)],-1);nn/=np.linalg.norm(nn,axis=-1,keepdims=True);o('flora_nor.jpg',nn*.5+.5)
o('flora_orm.jpg',np.stack([np.ones_like(H),np.where(xx<.5,.62,.42)+.05*nz,np.zeros_like(H)],-1))
