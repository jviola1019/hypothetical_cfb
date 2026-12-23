"""Posed athlete from the CC0 MakeHuman base mesh. numpy only (no Blender)."""
import gzip,json,os,numpy as np
D=os.environ.get('MH','annyx/anny/data/mpfb2')+'/'
def load():
    V=[];F=[];grp=None
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '):F.append([int(t.split('/')[0])-1 for t in l.split()[1:]])
    V=np.array(V)
    def tgt(n,w):
        for l in gzip.open(D+'targets/macrodetails/'+n+'.target.gz','rt'):
            if l[0]=='#' or not l.strip():continue
            a=l.split();V[int(a[0])]+=w*np.array([float(x) for x in a[1:4]])
    for r in ('african','asian','caucasian'):tgt(f'{r}-male-young',1/3)
    for m,w in (('maxmuscle-averageweight',.45),('maxmuscle-maxweight',.55)):
        tgt('universal-male-young-'+m,w)
        tgt('height/male-young-'+m+'-maxheight',.35*w)
        tgt('proportions/male-young-'+m+'-idealproportions',.7*w)
    V=np.stack([V[:,0],-V[:,2],V[:,1]],1)*.1          # z up, faces -y, metres
    g=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
    def cube(n):
        a,b=g[n][0];return V[a:b+1].mean(0)
    V0=V.copy()
    rig=json.load(open(D+'rigs/standard/rig.game_engine.json'));bones=rig.get('bones',rig)
    J={};T={};P={}
    for n,b in bones.items():
        h,t=b['head'],b['tail']
        if h.get('strategy')!='CUBE':
            J[n]=np.array(h['default_position']);T[n]=np.array(t['default_position'])
        else:
            J[n]=cube(h['cube_name']);T[n]=cube(t['cube_name']) if t.get('strategy')=='CUBE' else J[n]+[0,0,.1]
        P[n]=b.get('parent') or None
    names=list(bones);W=np.zeros((len(V),len(names)))
    w=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
    for n,l in w.items():
        if n in names:
            for i,x in l:W[int(i),names.index(n)]=x
    s=W.sum(1,keepdims=True);W=np.where(s>0,W/np.maximum(s,1e-9),0)
    F=[f for f in F if max(f)<13380]
    return V0,F,W,names,J,T,P
def rot(axis,deg):
    a=np.array(axis,float);a/=np.linalg.norm(a);t=np.radians(deg);K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def aim(u,v):
    u=np.array(u,float)/np.linalg.norm(u);v=np.array(v,float)/np.linalg.norm(v);c=np.cross(u,v);s=np.linalg.norm(c)
    if s<1e-8:return np.eye(3)
    return rot(c,np.degrees(np.arctan2(s,u@v)))
def order(P):
    o=[]
    def go(n):
        if n in o:return
        if P[n]:go(P[n])
        o.append(n)
    for n in P:go(n)
    return o
def pose(names,J,T,P,spec,root=(0,0,0)):
    """spec[bone]=dict(rel=R local world-axis rotation | dir=world direction, twist=deg)."""
    R={};N={}
    for n in order(P):
        p=P[n];Rp=R[p] if p else np.eye(3)
        N[n]=(N[p]+Rp@(J[n]-J[p])) if p else J[n]+np.array(root)
        s=spec.get(n,{});Rn=Rp
        if 'rel' in s:Rn=s['rel']@Rp
        if 'dir' in s:
            cur=Rp@(T[n]-J[n]);Rn=aim(cur,s['dir'])@Rp
            if 'twist' in s:Rn=rot(s['dir'],s['twist'])@Rn
        R[n]=Rn
    return R,N
def skin(V,W,names,J,R,N):
    out=np.zeros_like(V)
    for i,n in enumerate(names):
        w=W[:,i:i+1]
        if w.any():out+=w*((V-J[n])@R[n].T+N[n])
    return out
if __name__=='__main__':
    V,F,W,names,J,T,P=load()
    print(V[:13380].min(0),V[:13380].max(0))
    for n in ('Root','pelvis','spine_01','spine_02','spine_03','neck_01','head','clavicle_l','upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','ball_l','middle_01_l','thumb_01_l'):
        print(n,P[n],J[n].round(3),T[n].round(3))
