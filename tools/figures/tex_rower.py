import cv2,numpy as np
T='../tex/';rd=lambda f:cv2.imread(T+f).astype(np.float32)/255
sm=lambda a,n=1024:cv2.resize(a,(n,n),interpolation=cv2.INTER_AREA);w=lambda f,a:cv2.imwrite(T+f,(np.clip(a,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,92])
w('oar_bc.jpg',sm(rd('wood_bc.jpg')));w('oar_nor.jpg',sm(rd('weathered_planks_nor_gl_2k.jpg')));o=sm(rd('wood_orm.jpg'));o[...,1]=o[...,1]*.8;w('oar_orm.jpg',o)
c=rd('rskin_col.png');N=c.shape[0];r=np.random.default_rng(1);pore=cv2.GaussianBlur(r.standard_normal((N,N)).astype(np.float32),(0,0),1.1);pore/=pore.std()
n=rd('rskin_nraw.png')*2-1;gx=cv2.Sobel(pore,5,1,0)*.012;gy=cv2.Sobel(pore,5,0,1)*.012;n[...,2]-=gx;n[...,1]+=gy;n/=np.linalg.norm(n,axis=-1,keepdims=True)
a=cv2.resize(cv2.GaussianBlur(rd('rskin_aoraw.png')[...,0],(0,0),1.2),(N,N));w('rskin_bc.jpg',c*(1+.025*pore[...,None]));w('rskin_nor.jpg',n*.5+.5);w('rskin_orm.jpg',np.stack([0*a,.56+.04*pore+.12*(c.mean(-1)<.2),a],-1))
