"""Pre-render one football player: beauty + colour masks. Run: python player.py ROLE OUT [scale] [samples] [beauty|all]"""
import sys,os,math,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from body import *
from skimage.measure import marching_cubes
ROLE,OUT=sys.argv[1],sys.argv[2];SC=float(sys.argv[3]) if len(sys.argv)>3 else .5
SPP=int(sys.argv[4]) if len(sys.argv)>4 else 24;PASSES=sys.argv[5] if len(sys.argv)>5 else 'beauty'
V,F,W,names,J,T,P=load();RAW=V.copy();BR=[];nb=13380;V=V[:nb];W=W[:nb]
ix={n:i for i,n in enumerate(names)}
# ---- topology helpers
E=np.array([(f[i],f[(i+1)%len(f)]) for f in F for i in range(len(f))]);E=np.unique(np.sort(E,1),axis=0)
def smooth(X,mask,it,l=.5):
    X=X.copy();m=mask.astype(float)[:,None]
    e=E[mask[E[:,0]]&mask[E[:,1]]];deg=np.zeros(len(X));np.add.at(deg,e[:,0],1);np.add.at(deg,e[:,1],1);deg=np.maximum(deg,1)[:,None]
    for _ in range(it):
        s=np.zeros_like(X);np.add.at(s,e[:,0],X[e[:,1]]);np.add.at(s,e[:,1],X[e[:,0]]);X+=m*l*(s/deg-X)
    return X
def normals(X):
    n=np.zeros_like(X)
    for f in F:
        a=np.cross(X[f[1]]-X[f[0]],X[f[2]]-X[f[0]])
        for i in f:n[i]+=a
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def g(X,c,r):return np.exp(-(((X-np.array(c))/np.array(r))**2).sum(1))
def sst(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
Nr=normals(V);V=V+Nr*(.010*np.clip(sum(W[:,names.index(b)] for b in names if 'upperarm' in b or 'lowerarm' in b),0,1)+.007*(W[:,names.index('calf_l')]+W[:,names.index('calf_r')])+.012*W[:,names.index('neck_01')])[:,None];side=np.sign(V[:,0]);ax=np.abs(V[:,0]);X=np.stack([ax,V[:,1],V[:,2]],1)
armW=sum(W[:,ix[n]] for n in names if any(k in n for k in('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')))
handW=sum(W[:,ix[n]] for n in names if any(k in n for k in('hand','index','middle','ring','pinky','thumb')))
footW=sum(W[:,ix[n]] for n in names if 'foot' in n or 'ball' in n)
headW=W[:,ix['head']]+W[:,ix['neck_01']]
ua=(X-J['upperarm_l'])@((J['lowerarm_l']-J['upperarm_l'])/np.linalg.norm(J['lowerarm_l']-J['upperarm_l'])**2)   # 0 shoulder..1 elbow
la=(X-J['lowerarm_l'])@((J['hand_l']-J['lowerarm_l'])/np.linalg.norm(J['hand_l']-J['lowerarm_l'])**2)
z=V[:,2]
def shell(sel,off,it=0,big=None):
    """Offset copy of the selected body verts (rest pose)."""
    Y=V.copy()
    if it:Y=smooth(Y,sel,it)
    n=normals(Y);Y=Y+n*np.asarray(off).reshape(-1,1) if np.ndim(off) else Y+n*off
    return Y
isarm=armW>.5
# ---- jersey with shoulder pads
js=((z>.24)&(~isarm)&(headW<.62)&(z<.93))|((armW>.3)&(ua<.70)&(handW<.01)&(la<0))
def rim(sel):
    c={}
    for f in F:
        if all(sel[i] for i in f):
            for i in range(len(f)):
                e=tuple(sorted((f[i],f[(i+1)%len(f)])));c[e]=c.get(e,0)+1
    return np.unique([i for e,k in c.items() if k==1 for i in e])
def snapz(Y,sel,lo,hi,zz):
    for i in rim(sel):
        if lo<Y[i,2]<hi and not isarm[i]:Y[i,2]=zz
AX=(J['lowerarm_l']-J['upperarm_l'])
jY=V.copy();rj=rim(js);cuff=rj[(armW[rj]>.6)&(ua[rj]>.3)];waistr=rj[(~isarm[rj])&(jY[rj][:,2]<.33)]
jY=smooth(jY,js,22)
UE=.72;cur=(np.stack([np.abs(jY[:,0]),jY[:,1],jY[:,2]],1)-J['upperarm_l'])@AX/(AX@AX)
jY[cuff]+=((UE-cur[cuff])[:,None]*AX)*np.stack([side[cuff],1+0*cuff,1+0*cuff],1);jY[waistr,2]=.255
nj=normals(jY)
waist=np.exp(-((z-.42)/.13)**2)*(~isarm);off=.016+.010*sst(z,.45,.6)*(~isarm)+waist*(.004+.012*sst(ax,.06,.16))
jY=jY+nj*off[:,None]
def plat(c,r,k=4):return np.exp(-((((X-np.array(c))/np.array(r))**2).sum(1))**(k/2))
jY=smooth(jY,js,10)
pad=plat((.205,-.02,.80),(.125,.17,.105));jY+=pad[:,None]*np.stack([side*.084,0*z,.080+0*z],1)
cap=plat((.285,-.03,.70),(.085,.13,.085));jY+=cap[:,None]*np.stack([side*.078,0*z,.020+0*z],1)
chest=np.exp(-((ax/.23)**6))*np.exp(-(((z-.735)/.115)**4));jY[:,1]+=np.where(V[:,1]<0,-1,1)*chest*.058
yoke=np.exp(-((ax-.12)/.075)**2)*np.exp(-(((z-.86)/.06)**2));jY[:,2]+=yoke*.030
sl=((armW>.3)&js)*sst(ua,.25,.6);jY+=nj*(sl*.004)[:,None]
jY=smooth(jY,js,5)
# loose fabric folds near the waist
wv=np.exp(-((z-.36)/.07)**2)*js;jY+=nj*(wv*(.006+.004*np.sin(np.arctan2(V[:,1],V[:,0])*7+z*30)))[:,None]
# ---- pants
ps=(z<.40)&(z>-.37)&(~isarm)
pY=smooth(V,ps,14);rp=rim(ps);rp=rp[pY[rp][:,2]<-.2];pY[rp,2]=-.355;np_=normals(pY);pY=pY+np_*.011
tp=plat((.140,-.13,.055),(.066,.08,.115),6);kp=plat((.168,-.09,-.250),(.055,.06,.075),6);hp=g(X,(.20,.0,.27),(.04,.09,.06))
pY+=np_*((tp*.020+kp*.024+hp*.016))[:,None];pY=smooth(pY,ps,1);pY-=np_*(.022*sst(z,.235,.275))[:,None]
# ---- socks, shoes, gloves, bands
ss=(z<-.47)&(z>-.765)&(~isarm)&(V[:,1]>-.09);sY=smooth(V,ss,3)+Nr*.006
fs=(z<-.70)&(~isarm)
fY=smooth(V,fs,26);fY=fY+normals(fY)*.017;lo=V[:,2].min()
sole=lo-.012;fY[:,2]=np.where(fs&(fY[:,2]<lo+.02),sole+(fY[:,2]-(lo-.02))*.25,fY[:,2])
gs=(armW>.5)&(la>.93);gY=V+Nr*.0028
bs=(armW>.5)&(la>.70)&(la<.93)&(handW<.6);bY=smooth(V,bs,4)+Nr*.008
skinsel=~(((z<.80)&(z>-.22)&(~isarm)&(headW<.3))|((armW>.5)&(ua<.20))|((z<-.66)&(~isarm)))
# ---- pose
CAM=dict(yaw=0)
if ROLE=='qb':     # cocked to throw, front arm out
    yaw=-20
    sp=dict(pelvis=dict(rel=rot([0,0,1],-16)),spine_01=dict(rel=rot([1,0,0],4)),spine_02=dict(rel=rot([0,0,1],-8)),spine_03=dict(rel=rot([0,0,1],-8)),
      neck_01=dict(rel=rot([0,0,1],18)),head=dict(rel=rot([0,0,1],26)@rot([1,0,0],0)),
      thigh_l=dict(dir=(.40,-.26,-.88)),calf_l=dict(dir=(.16,.16,-1)),foot_l=dict(dir=(.45,-.80,-.40)),
      thigh_r=dict(dir=(-.40,-.05,-.92)),calf_r=dict(dir=(-.20,.38,-.92)),foot_r=dict(dir=(-.55,-.70,-.42)))
elif ROLE=='defender':   # linebacker breakdown: wide base, hips down, hands up and open
    yaw=18
    sp=dict(pelvis=dict(rel=rot([1,0,0],20)@rot([0,0,1],6)),spine_01=dict(rel=rot([1,0,0],8)),spine_02=dict(rel=rot([1,0,0],6)@rot([0,0,1],-4)),spine_03=dict(rel=rot([1,0,0],3)),
      neck_01=dict(rel=rot([1,0,0],-14)),head=dict(rel=rot([1,0,0],-16)@rot([0,0,1],6)),
      thigh_l=dict(dir=(.46,-.56,-.69)),calf_l=dict(dir=(.12,.40,-.91)),foot_l=dict(dir=(.38,-.84,-.38)),
      thigh_r=dict(dir=(-.56,-.34,-.76)),calf_r=dict(dir=(-.16,.44,-.88)),foot_r=dict(dir=(-.52,-.75,-.40)))
else:              # runner: ball tucked, free arm driving, high knee
    yaw=20
    sp=dict(pelvis=dict(rel=rot([1,0,0],12)@rot([0,0,1],10)),spine_01=dict(rel=rot([1,0,0],7)),spine_02=dict(rel=rot([0,0,1],-8)),spine_03=dict(rel=rot([0,0,1],-10)@rot([1,0,0],4)),
      neck_01=dict(rel=rot([1,0,0],-10)),head=dict(rel=rot([1,0,0],-8)@rot([0,0,1],10)),
      upperarm_r=dict(dir=(-.42,.30,-.85)),lowerarm_r=dict(dir=(.18,-.95,.12)),hand_r=dict(dir=(.55,-.75,.25)),
      upperarm_l=dict(dir=(.62,-.45,-.55)),lowerarm_l=dict(dir=(-.20,-.88,.50)),hand_l=dict(dir=(-.1,-.75,.65)),
      thigh_l=dict(dir=(.10,-.80,-.52)),calf_l=dict(dir=(.05,.50,-.86)),foot_l=dict(dir=(.05,-.82,-.45)),
      thigh_r=dict(dir=(-.12,.42,-.90)),calf_r=dict(dir=(-.06,.80,-.55)),foot_r=dict(dir=(-.05,-.10,-1)))
def pframe(hd,pn):
    hd=np.array(hd,float);hd/=np.linalg.norm(hd);pn=np.array(pn,float);pn-=hd*(hd@pn);pn/=np.linalg.norm(pn);return np.stack([hd,pn,np.cross(hd,pn)],1)
def restframe(s_):
    hd=J['middle_01_'+s_]-J['hand_'+s_];k=J['index_01_'+s_]-J['pinky_01_'+s_];n=np.cross(k,hd)
    if n[2]>0:n=-n
    return pframe(hd,n)
def reach(s_,target,hint,hd,pn):
    """Two-bone IK: put the wrist on target with the elbow toward hint; orient the hand (direction, palm normal)."""
    R,N=pose(names,J,T,P,sp);A=N['upperarm_'+s_];l1=np.linalg.norm(J['lowerarm_'+s_]-J['upperarm_'+s_]);l2=np.linalg.norm(J['hand_'+s_]-J['lowerarm_'+s_])
    t=np.array(target,float)-A;d=min(np.linalg.norm(t),(l1+l2)*.995);u=t/np.linalg.norm(t);h=np.array(hint,float);h-=u*(h@u);h/=np.linalg.norm(h)
    c=(l1*l1+d*d-l2*l2)/(2*l1*d);el=A+u*l1*c+h*l1*math.sqrt(max(0,1-c*c));w=A+u*d
    sp['upperarm_'+s_]=dict(dir=el-A);sp['lowerarm_'+s_]=dict(dir=w-el)
    R,N=pose(names,J,T,P,sp);Rh=pframe(hd,pn)@restframe(s_).T;sp['hand_'+s_]=dict(rel=Rh@R['lowerarm_'+s_].T)
R,N=pose(names,J,T,P,sp)
if ROLE=='qb':
    ch=R['spine_03']@(np.array([-.15,-.34,.905])-J['spine_03'])+N['spine_03'];BC=ch;BA=np.array([.50,-.25,.62]);BA/=np.linalg.norm(BA)
    rt=np.array([-.9,.30,.10]);rt-=BA*(rt@BA);rt/=np.linalg.norm(rt);lt=-rt
    reach('r',BC+rt*.105-BA*.12+np.array([0,.03,0]),(-.8,.1,-.7),BA+rt*.10,-rt)
    reach('l',N['upperarm_l']+np.array([.27,-.34,-.06]),(.55,.2,-.8),(.25,-.70,.55),(-.35,-.55,-.75))
    CU=(20,14)
elif ROLE=='defender':
    reach('l',N['upperarm_l']+np.array([.27,-.36,-.06]),(.75,.25,-.6),(-.05,-.50,.86),(-.25,-.95,-.25))
    reach('r',N['upperarm_r']+np.array([-.20,-.38,-.17]),(-.75,.25,-.6),(.10,-.55,.83),(.25,-.95,-.25))
    CU=(16,16)
else:
    R0=R['spine_03'];BC=R0@(np.array([-.235,-.20,.56])-J['spine_03'])+N['spine_03'];BA=np.array([.10,-.80,.55]);BA/=np.linalg.norm(BA)
    out=np.array([-.85,-.35,-.40]);out-=BA*(out@BA);out/=np.linalg.norm(out)
    reach('r',BC+out*.085+BA*.045,(-.6,.7,-.5),BA*.8+np.array([.35,0,.1])-out*.1,-out)
    reach('l',N['upperarm_l']+np.array([.10,-.30,-.02]),(.75,.35,-.6),(-.25,-.45,.85),(-.9,.1,-.2))
    CU=(30,38)
R,N=pose(names,J,T,P,sp)
def addcurl(s,amt):
    fr=restframe(s);k=np.cross(fr[:,0],fr[:,1])       # rotating the fingers about this axis closes them toward the palm
    for f in('index','middle','ring','pinky'):
        prev='hand_'+s
        for q in('01','02','03'):
            n=f'{f}_{q}_{s}';N[n]=N[prev]+R[prev]@(J[n]-J[prev]);R[n]=R[prev]@rot(k,amt);prev=n
    prev='hand_'+s
    for q in('01','02','03'):
        n=f'thumb_{q}_{s}';N[n]=N[prev]+R[prev]@(J[n]-J[prev]);R[n]=R[prev]@(rot(k,amt*.5) if q=='01' else np.eye(3));prev=n
addcurl('r',CU[0]);addcurl('l',CU[1])
sk=lambda Y:skin(Y,W,names,J,R,N)
# ---- blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module='cycles');S=bpy.context.scene;S.render.engine='CYCLES'
def mesh(name,Y,faces,mat,attrs={},sub=2,solid=0):
    used=np.unique(np.concatenate([np.array(f) for f in faces]));m=-np.ones(len(Y),int);m[used]=np.arange(len(used))
    me=bpy.data.meshes.new(name);me.from_pydata(Y[used].tolist(),[],[[int(m[i]) for i in f] for f in faces]);
    for k,a in attrs.items():
        a=np.asarray(a,float)[used]
        if a.ndim==1:at=me.attributes.new(k,'FLOAT','POINT');at.data.foreach_set('value',a)
        else:at=me.attributes.new(k,'FLOAT_VECTOR','POINT');at.data.foreach_set('vector',a.ravel())
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.update()
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o);o.data.materials.append(mat)
    if solid:
        md=o.modifiers.new('s','SOLIDIFY');md.thickness=solid;md.offset=-1
    if sub:
        md=o.modifiers.new('u','SUBSURF');md.levels=md.render_levels=sub
    return o
def fsel(sel):return [f for f in F if all(sel[i] for i in f)]
class Mat:
    """Principled material plus the flat id colours each mask pass needs."""
    all=[]
    def __init__(s,name,color,rough=.6,ids=(0,0,0),ids2=(0,0,0),spec=.4,coat=0,bump=None,fields=None,stripe=None,metal=0,sheen=0):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.kw=dict(color=color,rough=rough,ids=ids,ids2=ids2,spec=spec,coat=coat,bump=bump,fields=fields,stripe=stripe,metal=metal,sheen=sheen);Mat.all.append(s);s.build('beauty')
    def build(s,mode):
        k=s.kw;nt=s.m.node_tree;nt.nodes.clear();L=nt.links;nn=nt.nodes.new;out=nn('ShaderNodeOutputMaterial')
        def attr(n):a=nn('ShaderNodeAttribute');a.attribute_name=n;return a
        if mode=='beauty':
            b=nn('ShaderNodeBsdfPrincipled');c=k['color'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=k['rough'];b.inputs['Specular IOR Level'].default_value=k['spec'];b.inputs['Coat Weight'].default_value=k['coat'];b.inputs['Coat Roughness'].default_value=.08;b.inputs['Metallic'].default_value=k['metal'];b.inputs['Sheen Weight'].default_value=k['sheen']
            if k['bump']:
                h=None
                for sc,st,dist,strch in k['bump']:
                    no=nn('ShaderNodeTexNoise');no.inputs['Scale'].default_value=sc;no.inputs['Detail'].default_value=3;no.inputs['Distortion'].default_value=dist
                    a=attr('rest');mp=nn('ShaderNodeMapping');mp.inputs['Scale'].default_value=strch;L.new(a.outputs['Vector'],mp.inputs['Vector']);L.new(mp.outputs['Vector'],no.inputs['Vector'])
                    bu=nn('ShaderNodeBump');bu.inputs['Strength'].default_value=1;bu.inputs['Distance'].default_value=st;L.new(no.outputs[0],bu.inputs['Height'])
                    if h:L.new(h.outputs['Normal'],bu.inputs['Normal'])
                    h=bu
                L.new(h.outputs['Normal'],b.inputs['Normal'])
            L.new(b.outputs[0],out.inputs[0])
        else:
            e=nn('ShaderNodeEmission');L.new(e.outputs[0],out.inputs[0])
            if mode in('m1','m3'):
                base=k['ids'] if mode=='m1' else k['ids2'];e.inputs[0].default_value=(*base,1)
                if mode=='m3' and k['stripe']:
                    a=attr(k['stripe']);mr=nn('ShaderNodeMapRange');mr.inputs['From Min'].default_value=-.0008;mr.inputs['From Max'].default_value=.0008;L.new(a.outputs['Fac'],mr.inputs['Value'])
                    mx=nn('ShaderNodeMix');mx.data_type='RGBA';L.new(mr.outputs['Result'],mx.inputs[0]);mx.inputs[6].default_value=(*base,1);mx.inputs[7].default_value=(1,0,0,1);L.new(mx.outputs[2],e.inputs[0])
            else:
                if mode in(k['fields'] or ()):a=attr(mode);L.new(a.outputs['Vector'],e.inputs[0])
                else:e.inputs[0].default_value=(0,0,0,1)
U=(.72,.72,.72)
skinc=(.36,.185,.115) if ROLE=='qb' else (.135,.062,.036)
fab=[(12,.006,.5,(1.2,1,.5)),(900,.0005,0,(1,1,1))]
Mjer=Mat('jersey',U,.62,(1,0,0),fields=('num','shn','slv'),stripe='colr',bump=fab,sheen=.1)
Mpan=Mat('pants',U,.42,(0,0,1),fields=('lat',),bump=[(20,.006,.8,(1,1,.4)),(700,.0004,0,(1,1,1))])
Mhel=Mat('helmet',U,.22,(0,1,0),fields=('hx',),coat=1)
Mskin=Mat('skin',skinc,.55,spec=.25,bump=[(260,.0006,0,(1,1,1))])
Msock=Mat('sock',(.72,.72,.72),.8,ids2=(0,0,1));Mshoe=Mat('shoe',(.03,.03,.035),.35,spec=.5);Msole=Mat('sole',(.75,.75,.75),.5)
Mglv=Mat('glove',(.50,.51,.53),.5,bump=[(300,.0006,0,(1,1,1))]);Mband=Mat('band',(.72,.72,.72),.85);Mwr=Mat('wrist',(.03,.03,.035),.8)
Mmask=Mat('mask',(.60,.60,.60),.26,spec=.6,coat=.6,ids2=(0,1,0));Mbump=Mat('bumper',(.62,.62,.62),.3,coat=.5,ids2=(0,1,0));Meye=Mat('eye',(.62,.60,.57),.12,spec=.6);Miris=Mat('iris',(.035,.018,.010),.1,spec=.7);Mbrow=Mat('brow',(.012,.008,.006),.9);Mball=Mat('ball',(.17,.055,.024),.42,bump=[(420,.0009,0,(1,1,1))]);Mlace=Mat('lace',(.85,.85,.82),.6);Mdark=Mat('dark',(.012,.012,.014),.5);Mbelt=Mat('belt',(.06,.06,.07),.4)
for i in range(1):pass
# number coordinates (front of the jersey, rest pose), sleeve/pants stripes as signed distances in metres
headd=np.linalg.norm(np.stack([jY[:,0]/1.0,(jY[:,1]+.035)/1.12+.55*np.maximum(0,.07-ax)*(jY[:,1]<-.04),(jY[:,2]-.93)*.9],1),axis=1)-.118
num=np.stack([(jY[:,0]+.180)/.36,(jY[:,2]-(.425 if ROLE=='qb' else .440))/.40,0*z],1);num[(jY[:,1]>.0),1]=5   # chest chart: number below, wordmark above
shn=np.stack([(jY[:,0]-side*.215)/.150+.5,((jY[:,2]-.800)+(jY[:,1]+.110)*.62)/.135,ax],1)
slv=np.stack([(ua-.12)/(UE-.12),np.clip((armW-.30)*6,-1,1),0*z],1)
lat=np.stack([.5+(pY[:,1]+.020)/.13,(ax-.125-.05*sst(z,.0,.3))*20,0*z],1)
colr=.017-np.abs(headd)
rest=dict(rest=V)
if True:
    mesh('skin',sk(V),fsel(skinsel),Mskin.m,rest)
    PB=sk(jY-nj*.010);col=mesh('pads',PB,fsel(js),Mdark.m,rest,sub=1)
    big=jY+nj*(.006+.007*np.exp(-((z-.42)/.12)**2)*(~isarm)+.002*(armW>.3))[:,None]
    pin=np.clip(np.maximum(sst(-z,-.31,-.27)*(~isarm),sst(-headd,-.035,-.012)),0,1)
    JO=mesh('jersey',sk(big),fsel(js),Mjer.m,dict(rest=jY,num=num,shn=shn,slv=slv,colr=colr),sub=0)
    used=np.unique(np.concatenate([np.array(f) for f in fsel(js)]));vg=JO.vertex_groups.new(name='pin')
    for i,v in enumerate(used):vg.add([i],float(pin[v]),'REPLACE')
    md=JO.modifiers.new('u0','SUBSURF');md.levels=md.render_levels=2 if 'fine' in sys.argv else 1
    if 'nocloth' not in sys.argv:
        for o in (col,bpy.data.objects['skin']):
            o.modifiers.new('c','COLLISION');o.collision.thickness_outer=.004;o.collision.cloth_friction=12
        c=JO.modifiers.new('cl','CLOTH');q=c.settings;q.quality=7;q.mass=.35;q.tension_stiffness=18;q.compression_stiffness=14;q.shear_stiffness=6;q.bending_stiffness=.25;q.air_damping=2;q.shrink_min=-.03;q.vertex_group_mass='pin';q.pin_stiffness=1
        c.collision_settings.distance_min=.004;c.collision_settings.collision_quality=3;c.collision_settings.use_self_collision=False
        c.point_cache.frame_start=1;c.point_cache.frame_end=40
    md=JO.modifiers.new('sm','SMOOTH');md.iterations=2;md.factor=.4
    md=JO.modifiers.new('u1','SUBSURF');md.levels=md.render_levels=1
    md=JO.modifiers.new('s','SOLIDIFY');md.thickness=.004;md.offset=-1
    JER=bpy.data.objects['jersey'];SKN=None
    mesh('pants',sk(pY),fsel(ps),Mpan.m,dict(rest=pY,lat=lat),solid=.003)
    mesh('sock',sk(sY),fsel(ss),Msock.m,rest);pass
    if ROLE!='qb':mesh('glove',sk(gY),fsel(gs),Mglv.m,rest)
    mesh('band',sk(bY),fsel(bs),Mwr.m,rest,solid=.003)
tw=[];tf=[];pb=R['pelvis'];P0=lambda q:pb@(np.array(q)-J['pelvis'])+N['pelvis']
for i in range(9):
    for j in range(13):
        u_,v_=i/8,j/12;tw.append(P0((.030+.075*u_,-.185-.020*math.sin(u_*9+v_*2)*v_-.012*v_,.325-.24*v_)))
for i in range(8):
    for j in range(12):tf.append([i*13+j,i*13+j+1,(i+1)*13+j+1,(i+1)*13+j])
mesh('towel',np.array(tw),tf,Mband.m,dict(rest=np.array(tw)),sub=2,solid=.004)
EV=RAW[14598:14742];
for a_,b_ in((14598,14670),(14670,14742)):
    c=RAW[a_:b_].mean(0);r_=np.linalg.norm(RAW[a_:b_]-c,axis=1).max()*.93
    for mt,rr,off_ in((Meye,r_,0),(Miris,r_*.52,r_*.62)):
        n=24;u,v=np.meshgrid(np.linspace(0,2*np.pi,n+1)[:-1],np.linspace(0,np.pi,n));pt=np.stack([c[0]+rr*np.sin(v)*np.cos(u)+ (.0015 if ROLE=='qb' else 0),c[1]-off_+rr*(.85 if off_ else 1)*np.sin(v)*np.sin(u),c[2]+rr*np.cos(v)],-1).reshape(-1,3)
        mesh('eye',(pt-J['head'])@R['head'].T+N['head'],[[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i] for j in range(n-1) for i in range(n)],mt.m,dict(rest=pt),sub=0)
    sx=np.sign(c[0]);tb=[(c[0]+sx*q,c[1]-d,c[2]+h) for q,d,h in((-.017,.012,.017),(-.004,.013,.0215),(.012,.008,.021),(.022,.0,.015))]
    BR.append(tb)
# ---- helmet: signed-distance shell in the head's rest frame
hc=np.array([0,-.052,1.072])
r=.0034;lo_,hi_=np.array([-.17,-.25,.86]),np.array([.17,.14,1.26])
xs=[np.arange(lo_[i],hi_[i],r) for i in range(3)];GX,GY,GZ=np.meshgrid(*xs,indexing='ij')
def ell(c,rr):
    q=np.sqrt(((GX-c[0])/rr[0])**2+((GY-c[1])/rr[1])**2+((GZ-c[2])/rr[2])**2);return (q-1)*min(rr)
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k):return -smin(-a,-b,k)
crown=ell(hc+[0,.012,.026],(.128,.152,.137));low=ell(hc+[0,.002,-.045],(.121,.138,.112))
outer=smin(crown,low,.05);inner=outer+.014
bottom=(hc[2]-.125)+(GY-hc[1])*-.18-GZ                              # keep above a slanted hem
sh=smax(outer,-inner,.004);sh=smax(sh,bottom,.012)
brow=hc[2]+.040
def rbox(c,h,rd):
    q=[np.abs(G-c[i])-h[i]+rd for i,G in enumerate((GX,GY,GZ))];return np.sqrt(sum(np.maximum(a,0)**2 for a in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-rd
opening=rbox((0,hc[1]-.150,brow-.14),(.099,.112,.14),.045)
sh=smax(sh,-opening,.010)
ear=np.sqrt((GY-hc[1]-.010)**2+(GZ-hc[2]+.030)**2)-.0135;sh=smax(sh,-np.maximum(ear,.08-np.abs(GX)),.004)
hv,hf,_,_=marching_cubes(sh,0);hv=hv*r+lo_;hf=hf[:,::-1]
def head(Y):return (Y-J['head'])@R['head'].T+N['head']
a=np.abs(hv[:,0]);hx=np.stack([.5+hv[:,0]/.16,(hv[:,2]-hc[2]-.005)*20,0*a],1);o=mesh('helmet',head(hv),[list(map(int,f)) for f in hf],Mhel.m,dict(rest=hv,hx=hx),sub=0)
md=o.modifiers.new('sm','SMOOTH');md.iterations=6;md.factor=.5
def tube(pts,rad,mat,xf=lambda p:p,cyc=False):
    cu=bpy.data.curves.new('t','CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=4;cu.resolution_u=12;sp_=cu.splines.new('NURBS');p=xf(np.array(pts,float));sp_.points.add(len(p)-1)
    for q,c in zip(sp_.points,p):q.co=(*c,1)
    sp_.order_u=3;sp_.use_endpoint_u=True;sp_.use_cyclic_u=cyc;o=bpy.data.objects.new('t',cu);S.collection.objects.link(o);cu.materials.append(mat.m);return o
def bar(zz,hw,front,back,dz=0,n=9):
    out=[]
    for t in np.linspace(-1,1,n):
        s=abs(t);x=hw*np.sign(t)*(1-(1-s)**1.7);y=front+(back-front)*s**3.2;out.append((x,y,zz+dz*s))
    return out
fy=hc[1]-.176;by=hc[1]-.070
for zz,hw,f_,b_,dz in ((brow-.012,.104,fy+.012,by+.006,.004),(hc[2]-.040,.111,fy-.004,by,.010),(hc[2]-.070,.110,fy-.004,by,.012),(hc[2]-.104,.092,fy+.004,by-.012,.034)):
    tube(bar(zz,hw,f_,b_,dz),.0058,Mmask,head)
for sx in(-1,1):
    tube([(sx*.030,fy+.014,brow-.012),(sx*.031,fy-.004,hc[2]-.02),(sx*.031,fy-.004,hc[2]-.07),(sx*.026,fy+.004,hc[2]-.104)],.0055,Mmask,head)
    tube([(sx*.092,by-.040,brow-.010),(sx*.098,by-.046,hc[2]-.02),(sx*.095,by-.040,hc[2]-.066),(sx*.078,by-.045,hc[2]-.088)],.0055,Mmask,head)
    tube([(sx*.112,hc[1]-.035,hc[2]-.055),(sx*.085,hc[1]-.085,hc[2]-.105),(sx*.035,hc[1]-.118,hc[2]-.118)],.006,Mband,head)
def blob(c,rr,mt,n=24):
    u,v=np.meshgrid(np.linspace(0,2*np.pi,n+1)[:-1],np.linspace(0,np.pi,n));sg=lambda q,e:np.sign(q)*np.abs(q)**e
    pts_=np.stack([c[0]+rr[0]*sg(np.sin(v),.5)*sg(np.cos(u),.5),c[1]+rr[1]*sg(np.sin(v),.5)*sg(np.sin(u),.5),c[2]+rr[2]*sg(np.cos(v),.5)],-1).reshape(-1,3)
    f_=[[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i] for j in range(n-1) for i in range(n)];return mesh('b',head(pts_),f_,mt.m,dict(rest=pts_),sub=1)
blob((0,hc[1]-.128,brow+.016),(.034,.012,.013),Mbump)
for sx in(-1,1):
    for q in((-.030,-.052),(-.012,-.068),(-.055,.030)):blob((sx*(.1235 if q[1]>-.06 else .119),hc[1]+q[0],hc[2]+q[1]),(.004,.006,.006),Mmask,10)
tube([(-.040,hc[1]-.112,hc[2]-.117),(0,hc[1]-.126,hc[2]-.120),(.040,hc[1]-.112,hc[2]-.117)],.015,Mband,head)
for tb in BR:tube(tb,.0030,Mbrow,head)
# ---- cleats
def cleat(s_):
    sx=1 if s_=='l' else -1;q=np.zeros(3);f=J['foot_'+s_];fv=V[(footW>.6)&(side==sx)];y0,y1=fv[:,1].min(),fv[:,1].max();x0=np.median(fv[:,0]);zl=fv[:,2].min()
    r_=.0032;xs=[np.arange(a,b,r_) for a,b in((x0-.075,x0+.075),(y0-.03,y1+.03),(zl-.035,zl+.16))];A,B,C=np.meshgrid(*xs,indexing='ij')
    def e(c,rr):return (np.sqrt(((A-c[0])/rr[0])**2+((B-c[1])/rr[1])**2+((C-c[2])/rr[2])**2)-1)*min(rr)
    L=y1-y0;up=smin(e((x0,y1-.055,zl+.040),(.043,.062,.062)),e((x0,y0+L*.52,zl+.038),(.045,.10,.055)),.04);up=smin(up,e((x0+sx*.004,y0+.075,zl+.024),(.051,.088,.044)),.035);up=smin(up,e((x0,y1-.075,zl+.095),(.046,.055,.050)),.035)
    body_=smax(up,zl-C,.004);foot=np.sqrt(((A-x0)/.053)**2+((B-(y0+y1)/2)/(L/2+.012))**2)-1;foot=foot*.05;slab=smax(smax(up-.006,C-(zl+.009),.003),(zl-.008)-C,.003)
    cl=np.full(A.shape,9.)
    for cx,cy in((-.026,.05),(.026,.05),(-.030,.095),(.030,.095),(-.022,L-.03),(.022,L-.03),(-.022,L-.07),(.022,L-.07)):
        cl=np.minimum(cl,np.maximum(np.hypot(A-x0-cx,B-y0-cy)-.0075,np.maximum((zl-.021)-C,C-zl)))
    xf=lambda Y:(Y-J['foot_'+s_])@R['foot_'+s_].T+N['foot_'+s_];org=np.array([x[0] for x in xs])
    for nm,fld,mt in(('shoe',body_,Mshoe),('sole',np.minimum(slab,cl),Msole)):
        v_,f_,_,_=marching_cubes(fld,0);v_=v_*r_+org;o=mesh(nm+s_,xf(v_),[list(map(int,t[::-1])) for t in f_],mt.m,dict(rest=v_),sub=0);md=o.modifiers.new('sm','SMOOTH');md.iterations=5;md.factor=.5
    for t in np.linspace(.30,.52,4):
        yy=y0+L*t;i=np.argmin(np.abs(xs[1]-yy));k=np.argmin(np.abs(xs[0]-x0));col=body_[k,i];zt=xs[2][np.where(col<0)[0].max()] if (col<0).any() else zl+.08
        tube([(x0-.026,yy,zt-.008),(x0,yy-.004,zt+.004),(x0+.026,yy,zt-.008)],.0030,Mlace,xf)
cleat('l');cleat('r')
# ---- football
def ball(center,axis,up):
    ax_=np.array(axis,float);ax_/=np.linalg.norm(ax_);u=np.array(up,float);u-=ax_*(u@ax_);u/=np.linalg.norm(u);w=np.cross(ax_,u);M=np.stack([ax_,u,w],1);c=np.array(center)
    n,m_=40,32;v=[];f=[];band=[]
    for i in range(n+1):
        t=-1+2*i/n;rad=.0865*(1-abs(t)**2.15)**.80 if abs(t)<1 else 0
        for j in range(m_):
            q=2*np.pi*j/m_;v.append(c+M@np.array([t*.142,rad*np.cos(q),rad*np.sin(q)]))
    for i in range(n):
        for j in range(m_):
            fc=[i*m_+j,i*m_+(j+1)%m_,(i+1)*m_+(j+1)%m_,(i+1)*m_+j];t=abs(-1+2*(i+.5)/n);f.append(fc);band.append(.62<t<.72)
    v=np.array(v);mesh('ball',v,[a for a,b in zip(f,band) if not b],Mball.m,dict(rest=v),sub=1);mesh('bs',v,[a for a,b in zip(f,band) if b],Mlace.m,sub=1)
    L_=lambda p:c+(np.array(p)@M.T)
    tube([(-.045,.0855,0),(0,.0890,0),(.045,.0855,0)],.0028,Mlace,L_)
    for t in np.linspace(-.036,.036,6):tube([(t,.0868,-.012),(t,.0895,0),(t,.0868,.012)],.0026,Mlace,L_)
if ROLE!='defender':ball(BC,BA,(0,-1,.2))
# ---- ground contact, camera, light
pts=np.concatenate([sk(V)]);zmin=pts[:,2].min()
W_,H_=dict(qb=(640,960),runner=(640,960),defender=(640,960))[ROLE];S.render.resolution_x=int(W_*SC);S.render.resolution_y=int(H_*SC);S.render.film_transparent=True
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);S.collection.objects.link(co);S.camera=co;cam.lens=85
from mathutils import Vector
zc=(pts[:,2].min()+pts[:,2].max())/2+.02;ht=pts[:,2].max()-pts[:,2].min()+.14
dist=ht/2/math.tan(cam.angle/2)*1.02 if True else 0
cam.sensor_fit='VERTICAL';cam.sensor_height=36;dist=ht/2/(18/85)*(1.05 if ROLE=="qb" else 1.0)
yr=math.radians(yaw);pos=Vector((math.sin(yr)*dist,-math.cos(yr)*dist,zc-.10));c0=pts.mean(0);tgt_=Vector((np.median(pts[:,0]),np.median(pts[:,1]),zc))
co.location=pos+Vector((tgt_.x,tgt_.y,0));co.rotation_euler=(tgt_-co.location).to_track_quat('-Z','Y').to_euler()
def light(az,el,dd,size,pw,col):
    l=bpy.data.lights.new('l','AREA');l.size=size;l.energy=pw;l.color=col;o=bpy.data.objects.new('l',l);S.collection.objects.link(o);A=math.radians(az)+yr;e=math.radians(el)
    o.location=tgt_+Vector((math.sin(A)*math.cos(e),-math.cos(A)*math.cos(e),math.sin(e)))*dd;o.rotation_euler=(tgt_-o.location).to_track_quat('-Z','Y').to_euler()
light(-50,50,4,.6,142,(1,.97,.92));light(38,10,4,2.5,13,(.80,.88,1));light(140,30,3.6,.6,250,(.82,.91,1));light(-142,36,3.6,.6,190,(.86,.93,1))
wo=bpy.data.worlds.new('w');S.world=wo;wo.use_nodes=True;bg=wo.node_tree.nodes['Background'];bg.inputs[0].default_value=(.55,.65,.85,1);bg.inputs[1].default_value=.16
S.cycles.device='CPU';S.cycles.use_denoising=True;S.cycles.max_bounces=4;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA'
def shoot(path,spp,vt):
    S.cycles.samples=spp;S.view_settings.view_transform=vt;S.render.filepath=os.path.abspath(path);bpy.ops.render.render(write_still=True)
import time;t0=time.time()
for fr in range(1,31):S.frame_set(fr)
print('cloth',time.time()-t0)
shoot(OUT+'-beauty.png',SPP,'Standard')
if PASSES=='all':
    from PIL import Image
    bg.inputs[1].default_value=0;S.cycles.use_denoising=False;S.render.dither_intensity=0
    for m in('m1','m3'):
        for x in Mat.all:x.build(m)
        shoot(f'{OUT}-{m}.png',24,'Raw')
    # design fields: one centred sample per pixel, float, so chart coordinates never blend across an edge
    S.cycles.pixel_filter_type='BOX';S.cycles.filter_width=.01;S.render.image_settings.file_format='OPEN_EXR';S.render.image_settings.color_depth='32';fl={}
    for m in('num','shn','slv','lat','hx'):
        for x in Mat.all:x.build(m)
        S.cycles.samples=1;S.view_settings.view_transform='Raw';S.render.filepath=os.path.abspath(f'{OUT}-{m}.exr');bpy.ops.render.render(write_still=True)
        im=bpy.data.images.load(S.render.filepath);w,h=im.size;fl[m]=np.array(im.pixels[:]).reshape(h,w,4)[::-1]
    np.savez_compressed(OUT+'-fields.npz',**{k:v[...,:3].astype('f4') for k,v in fl.items()})
    M1=np.asarray(Image.open(OUT+'-m1.png').convert('RGB'),float)/255;D_=np.zeros((h,w,3),np.uint8);q=lambda v:np.clip(np.rint(v*254)+1,1,255).astype(np.uint8);inn=lambda f:(f[...,0]>=0)&(f[...,0]<=1)&(f[...,1]>=0)&(f[...,1]<=1)
    jr=M1[...,0]>.02;n_=fl['num'];sh_=fl['shn'];sv=fl['slv'];on=jr&inn(n_);D_[on]=np.stack([q(n_[...,0]),q(n_[...,1]),0*n_[...,0]+40],-1)[on].astype(np.uint8)
    on=jr&inn(sh_)&(sh_[...,2]>.10)&(sv[...,0]<.16);D_[on]=np.stack([q(sh_[...,0]),q(sh_[...,1]),0*n_[...,0]+80],-1)[on].astype(np.uint8)
    on=jr&(sv[...,1]>0)&(sv[...,0]>=.12);D_[on]=np.stack([q(np.clip(sv[...,0],0,1)),0*n_[...,0],0*n_[...,0]+160],-1)[on].astype(np.uint8)
    he=M1[...,1]>.02;f=fl['hx'];on=he&(f[...,1]>0)&(f[...,0]>0)&(f[...,0]<1);D_[on]=np.stack([q(f[...,0]),0*f[...,0],0*f[...,0]+200],-1)[on].astype(np.uint8)
    pa=M1[...,2]>.02;f=fl['lat'];on=pa&(f[...,1]>0)&(f[...,0]>0)&(f[...,0]<1);D_[on]=np.stack([q(f[...,0]),0*f[...,0],0*f[...,0]+240],-1)[on].astype(np.uint8)
    Image.fromarray(D_).save(OUT+'-m2.png')
