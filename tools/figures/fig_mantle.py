# ---- 2. mantle: one large rounded sheet laid over the bowed head, brow edge overhanging, then drawn together at the breast
if 'A' not in globals():
    import sys;sys.path.insert(0,'.')
    from lib import *
    exec(open(ROOT+'/blender/mres.py').read());reset();q_=np.load(ROOT+'/blender/fig1.npz');v1=q_['v1'];sh=mesh('shroud',v1,q_['F']);A=np.load(ROOT+'/blender/fig1c.npz')['A'];BEND=25.
    gr=mesh('ground',[(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[(0,1,2,3)])
else: bpy.data.objects.remove(body)
co_m=mesh('shc',smoothv(A.reshape(-1,3),gridf(*A.shape[:2],True),1,.3),gridf(*A.shape[:2],True));collider(co_m,.006,12)
MU,MV=104,54;WID,FR,BK=1.72,.235,1.06                       # half sheet: across, crown->brow edge, crown->back hem
a_=np.linspace(-1,1,MU);b_=np.linspace(0,1,MV);aa,bb=np.meshgrid(a_,b_,indexing='ij')
yy=-FR+(FR+BK*(1-.34*np.abs(aa)**2.6)-.05*np.cos(3*aa+1))*bb;xx=aa*WID/2*(1-.10*np.clip(-yy/FR,0,1))
CR=np.array([0,-.045,1.808]);flat=np.stack([CR[0]+xx,CR[1]+yy,np.full_like(xx,CR[2])],-1)
rho=np.hypot(xx,yy);ph=np.arctan2(yy,xx);kr=np.where(rho<.24,rho,.24+(rho-.24)*.70);flat=np.stack([CR[0]+kr*np.cos(ph),CR[1]+kr*np.sin(ph),CR[2]-np.clip(rho-.24,0,None)*math.sqrt(1-.49)],-1)   # cloak cut as a cone, not a flat sheet
fold=1+.12*np.clip((rho-.25)/.5,0,1)*(np.cos(6*ph+.6)+.4*np.cos(9*ph+2.2)+.35*np.cos(4*ph+4))/1.4
c_=np.interp(rho,[0,.06,.16,.34,1.6],[1,.97,.80,.56,.40]);dr_=np.linspace(0,1.8,400);cc_=np.interp(dr_,[0,.06,.16,.34,1.6],[1,.93,.62,.55,.30]);zz_=np.r_[0,np.cumsum(np.sqrt(1-cc_[1:]**2)*np.diff(dr_))]
rr_=np.r_[0,np.cumsum(cc_[1:]*np.diff(dr_))];rs=np.interp(rho,dr_,rr_)*fold+.012;St=np.stack([CR[0]+rs*np.cos(ph)*1.12,CR[1]+rs*np.sin(ph)*1.0,CR[2]+.006-np.interp(rho,dr_,zz_)],-1)
St[...,1]-=.05*np.exp(-((St[...,2]-1.15)/.25)**2)*np.clip(-np.sin(ph),0,1)
brow=(bb<.03)&(np.abs(xx)<.085);pin=((rho<.022)|brow).astype(float);St[pin>0]=flat[pin>0]
M1=run('mantle drape',St,flat,pin,False,85,BEND*.8,30,7,3,.004);np.savez(ROOT+'/blender/m1.npz',M1=M1,pin=pin)
# hands draw the two front edges together
edge=M1[:,0];key=M1.copy();pin2=pin.copy();half=MU//2;tz=1.325
key[brow]=np.stack([xx[brow]*.92,-.262+1.6*xx[brow]**2-(yy[brow]+FR)*-.9,1.738-3.2*xx[brow]**2+(yy[brow]+FR)*.30],1)
for side,rng_ in((-1,range(0,half)),(1,range(half,MU))):
    j=min(rng_,key=lambda i:abs(edge[i,2]-tz)+(0 if abs(edge[i,0])>.02 else 1))
    front=v1[(np.abs(v1[:,0])<.05)&(np.abs(v1[:,2]-tz)<.04),1].min()
    tgt=np.array([-side*.018,front-.020-(.016 if side>0 else 0),tz+.012*side]);j0,j1=max(j-1,0),min(j+2,MU);d_=tgt-M1[j,1];key[j0:j1,0:3]=M1[j0:j1,0:3]*.35+M1[j,1]*.65+d_;pin2[j0:j1,0:3]=1;print('clasp',side,j,edge[j].round(3),'->',tgt.round(3))
M2=run('mantle draw',M1,None,pin2,False,70,BEND*.8,34,7,3,.004,key=key);np.savez(ROOT+'/blender/m2.npz',M2=M2,pin2=pin2)
bpy.data.objects.remove(co_m);collider(sh,.006,14)
M3=refine('mantle',M2,pin2,False,22,BEND*.8);mu,mv=M3.shape[:2];Fw=gridf(mu,mv,False);v2=M3.reshape(-1,3);wr=mesh('wrap',v2,Fw)
np.savez(ROOT+'/blender/fig2.npz',v=v2,mu=mu,mv=mv,F=Fw);save('fig2')
studio((520,1000));gr.hide_render=False
m=pbr('w',color=(.72,.68,.6),rfac=.9,double=True)
for o in(sh,wr): o.modifiers.clear();sm_=o.modifiers.new('s','SUBSURF');sm_.levels=sm_.render_levels=1;o.data.materials.append(m)
ps=[]
for n,l,t,L in(('b',(0,4.2,1.3),(0,0,.9),62),('q',(-2.9,3.,1.6),(0,0,.9),62),('s',(4.2,0,1.3),(0,0,.9),62),('f',(.3,-4.2,1.3),(0,0,.9),62),('c',(.35,-1.9,1.5),(0,0,1.4),62),('f3',(-2.6,-3.2,1.4),(0,0,.9),62)):
    p=f'{ROOT}/render/f1_{n}.png';shot(p,l,t,L);ps.append(p)
sheet(ps,ROOT+'/render/f1.png',6)
