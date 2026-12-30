# re-import the delivered GLBs and photograph them : check.py figure|boat|rower|all
import sys;sys.path.insert(0,'.')
from lib import *;what=sys.argv[-1];reset();FIG=(0,.20,.034)
def imp(n):
    b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{ROOT}/out/{n}.glb');N=[o for o in bpy.data.objects if o not in b];ms=[o for o in N if o.type=='MESH' and not o.name.startswith('Icos')]
    P=np.concatenate([(np.c_[co(o),np.ones(len(o.data.vertices))]@np.array(o.matrix_world).T)[:,:3] for o in ms]);print(n,'tris',sum(map(tris,ms)),'min',P.min(0).round(3),'max',P.max(0).round(3),'mats',len({m.name for o in ms for m in o.data.materials}),'actions',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions]);return N
ps=[]
def S(n,l,t,L):
    p=f'{ROOT}/render/{what}_{n}.png';shot(p,l,t,L);ps.append(p)
if what=='figure':
    imp('figure');studio((620,1100),.7);g=mesh('g',[(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[(0,1,2,3)]);g.data.materials.append(pbr('g',color=(.05,.045,.04),rfac=.8))
    S('back',(0,4.2,1.2),(0,0,.92),66);S('34',(-2.9,3.0,1.6),(0,0,.92),66);S('side',(4.2,.2,1.2),(0,0,.92),66);S('front',(.4,-4.2,1.2),(0,0,.92),66)
    sheet(ps,ROOT+'/out/preview_figure.png');bpy.context.scene.render.resolution_y=620;ps=[];S('close',(-1.1,1.7,1.75),(0,0,1.45),62);S('close2',(1.0,1.6,.6),(0,0,.45),50);S('close3',(-.9,-1.9,1.5),(0,0,1.35),60);S('hood',(.25,-1.5,1.5),(0,0,1.5),62);S('hoodL',(-1.1,-1.3,1.55),(0,0,1.5),62);S('head',(0,1.8,1.7),(0,0,1.45),62);sheet(ps,ROOT+'/render/figure_close.png',3)
if what=='boat':
    imp('boat');studio((1100,740),.7,True)
    S('back34',(-3.4,4.0,1.7),(0,0,.3),45);S('side',(6,.2,.9),(0,0,.3),50);S('front',(2.4,-4.6,1.1),(0,-.3,.35),45);S('stern',(0,5.6,2.1),(0,0,.3),50);S('in',(-1.3,2.6,2.0),(0,.2,.15),40);S('gar',(-2.0,.4,1.2),(0,-1.0,.62),50)
    sheet(ps,ROOT+'/out/preview_boat.png',3)
if what in('rower','all'):
    imp('boat');imp('rower')
    if what=='all':
        for o in imp('figure'):
            if o.parent is None: o.location=FIG
    sc=bpy.context.scene;sc.render.fps=30
if what=='rower':
    studio((900,800),.7,True)
    for n,f in(('b1',1),('b2',30),('b3',60),('b4',95)): sc.frame_set(f);S(n,(-1.6,4.4,1.7),(0,1.1,.5),52)
    sc.frame_set(30);S('side',(-3.6,1.0,1.2),(0,1.0,.5),55);S('hand',(.65,1.9,1.35),(.1,.95,.66),80);S('front',(1.3,-.9,1.3),(0,1.2,.75),50);S('head',(-.6,2.6,1.35),(0,1.3,.95),70)
    sheet(ps,ROOT+'/out/preview_rower.png',4)
if what=='all':
    studio((1200,760),.7,True);sc.frame_set(25)
    S('behind',(-2.2,6.4,1.7),(0,0,.65),52);S('low',(-3.6,4.2,.35),(0,.1,.75),48);S('side',(6.8,.6,1.1),(0,.1,.6),50);S('berlin',(-3.4,6.2,2.0),(0,0,.6),60)
    sheet(ps,ROOT+'/out/preview_assembled.png',2)
