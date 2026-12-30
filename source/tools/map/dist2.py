import pickle,json,math,re,gzip
from shapely.geometry import Polygon,LineString,box,Point
st,W,P,RED,BLUE,GREEN,UC=pickle.load(open('osm/h.pkl','rb'))
st['Salar Jung Museum']=(78.48226,17.37178);st['HITEC City']=(78.38314,17.44901)
def cl(n): return re.sub(r' \(.*\)| Metro Station| Metro','',n).replace('Mahatma Gandhi Bus Station','MGBS').replace('L. B. Nagar','LB Nagar')
D={}
for ln,L in(('R',RED),('B',BLUE),('G',GREEN),('C',UC)):
    for n in L:
        k=cl(n);x,y=st[n]
        D.setdefault(k,dict(x=x,y=y,l=''));D[k]['l']+=ln
D['Charminar'].update(x=78.47466,y=17.36220)
D['Tank Bund']=dict(x=78.4782,y=17.4170,l='S');D['Cyber Towers']=dict(x=78.3813,y=17.4506,l='S');D['Cable Bridge']=dict(x=78.3893,y=17.4304,l='S');D['Birla Mandir']=dict(x=78.4690,y=17.4062,l='S')
ALL=D;import os as _o
if _o.environ.get('ONLY'): D={k:v for k,v in D.items() if k in _o.environ['ONLY'].split(',')}
LN={'R':[cl(n) for n in RED],'B':[cl(n) for n in BLUE],'G':[cl(n) for n in GREEN],'C':[cl(n) for n in UC]}
HW={'motorway':16,'trunk':12,'primary':11,'secondary':9,'tertiary':7.5,'unclassified':6,'residential':5,'living_street':4,'service':3.5,'pedestrian':7,'motorway_link':7,'trunk_link':7,'primary_link':7,'secondary_link':6,'tertiary_link':6,'road':5}
from collections import defaultdict
grid=defaultdict(list)
for i,(c,t) in enumerate(W):
    ks=set((int(x*200),int(y*200)) for x,y in c)
    for k in ks: grid[k].append(i)
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import affinity
import random
import csv,sys
csv.field_size_limit(10**9)
GB=[];ctr=[(v['x'],v['y']) for v in D.values()]
cell=set((int(x*100)+i,int(y*100)+j) for x,y in ctr for i in(-1,0,1) for j in(-1,0,1))
for row in csv.reader(gzip.open('ms/g.csv.gz','rt')):
    y0,x0=float(row[0]),float(row[1])
    if (int(x0*100),int(y0*100)) not in cell or float(row[3])<.68 or float(row[2])<20: continue
    t0=row[4]
    if t0[:7]!='POLYGON': continue
    GB.append((float(row[3]),[tuple(map(float,q0.split())) for q0 in t0[9:].split(')')[0].split(',')][:-1]))
print('google',len(GB))
MS=[(1,g0[1]) for g0 in GB]+pickle.load(open('ms/hyd.pkl','rb'));NG=len(GB);mg=defaultdict(list)
for i,(h,c) in enumerate(MS): mg[(int(c[0][0]*200),int(c[0][1]*200))].append(i)
IT=('Cyber Towers','HITEC City','Raidurg','Durgam Cheruvu','Cable Bridge')
def lots(P,it):
    if P.area<(3200 if it else 330): return [P]
    m=P.minimum_rotated_rectangle;c=list(m.exterior.coords);a=math.atan2(c[1][1]-c[0][1],c[1][0]-c[0][0]);Q=affinity.rotate(P,-a,origin=(0,0),use_radians=True);x0,y0,x1,y1=Q.bounds
    sx,sy=(45,45) if it else (12,13);nx=max(1,round((x1-x0)/sx));ny=max(1,round((y1-y0)/sy));o=[]
    for i in range(nx):
        for j in range(ny):
            q=Q.intersection(box(x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny,x0+(x1-x0)*(i+1)/nx,y0+(y1-y0)*(j+1)/ny))
            for g in (q.geoms if hasattr(q,'geoms') else [q]):
                if g.geom_type=='Polygon' and g.area>14: o.append(affinity.rotate(g,a,origin=(0,0),use_radians=True))
    return o
import numpy as np,os
from shapely.ops import nearest_points,substring
from shapely import contains_xy
def midline(ls):
    # two mapped tracks -> one centre line
    ls=sorted(ls,key=lambda l:-l.length);o=[]
    for L in ls:
        if any(k.buffer(9).intersection(L).length>.6*L.length for k in o): continue
        p=[]
        n=max(2,int(L.length/8))
        for i in range(n+1):
            a=L.interpolate(i/n,normalized=True);b=[m.interpolate(m.project(a)) for m in ls if m is not L and 1.5<m.distance(a)<9]
            p.append(((a.x+b[0].x)/2,(a.y+b[0].y)/2) if b else (a.x,a.y))
        # smooth joins where only one side had a pair
        q0=[p[0]]+[tuple(sum(p[k][c] for k in range(max(0,i-2),min(len(p),i+3)))/len(range(max(0,i-2),min(len(p),i+3))) for c in(0,1)) for i in range(1,len(p)-1)]+[p[-1]]
        o.append(LineString(q0).simplify(.25))
    return o
STAT=dict(rm=0,cut=0,h=0,nh=0)
def heights(name):
    f0=f'ht/{name}.npy';return np.load(f0) if os.path.exists(f0) else None
def hof(HT,Pg):
    if HT is None: return 0
    x0,y0,x1,y1=Pg.bounds;c0=max(0,int(x0+600));c1=min(1200,int(x1+601));r0=max(0,int(600-y1));r1=min(1200,int(601-y0))
    if c1<=c0 or r1<=r0: return 0
    X,Y=np.meshgrid(np.arange(c0,c1)-599.5,599.5-np.arange(r0,r1));m=contains_xy(Pg,X,Y)
    v=HT[0,r0:r1,c0:c1];p=HT[1,r0:r1,c0:c1];q=v[m&(p>.3)&(v>1.5)]
    if q.size<3: return 0
    return float(np.percentile(q,75))
def keep(old,new):
    # drop slivers left after clearing roads and the metro
    if new.area<16: return False
    if new.area<.98*old.area:
        if new.area<.3*old.area and new.area<70: return False
        if new.area/new.length<1.15: return False
    return True
out={};tot=0
for name,d in D.items():
    R=430 if name in('Charminar','Tank Bund','Cyber Towers','Cable Bridge') else 340
    kx=111320*math.cos(math.radians(d['y']));f=lambda p:((p[0]-d['x'])*kx,(p[1]-d['y'])*110574)
    bb=box(-R,-R,R,R);ids=set()
    for a in range(int((d['x']-R/kx)*200)-1,int((d['x']+R/kx)*200)+2):
        for b in range(int((d['y']-R/110574)*200)-1,int((d['y']+R/110574)*200)+2): ids|=set(grid.get((a,b),()))
    r=[];b=[];w=[];g=[];rail=[];nm=[]
    names={}
    def q(co): return [round(v*10) if False else round(v,1) for p in co for v in p]
    for i in ids:
        c,t=W[i];pts=[f(p) for p in c]
        if 'highway' in t and t['highway'] in HW:
            L=LineString(pts)
            if not L.intersects(bb): continue
            L=L.intersection(bb).simplify(.6)
            for l in(L.geoms if hasattr(L,'geoms') else [L]):
                if l.geom_type!='LineString' or l.length<4: continue
                n=t.get('name:en') or t.get('name') or '';ni=names.setdefault(n,len(names)) if n else -1
                lanes=t.get('lanes','');wd=HW[t['highway']]
                if lanes.isdigit(): wd=max(wd*.8,min(18,int(lanes)*3.3))
                if t.get('oneway')=='yes' and not lanes: wd=max(5,wd*.8)
                r.append([round(wd,1),1 if t.get('oneway')=='yes' else 0,list(HW).index(t['highway']),1 if t.get('bridge')=='yes' else 0,ni]+q(l.coords))
        elif 'building' in t and len(pts)>3:
            try: Pn=Polygon(pts).buffer(0)
            except: continue
            if Pn.is_empty or Pn.geom_type!='Polygon' or Pn.area<16 or not bb.contains(Pn.centroid): continue
            Pn=Pn.simplify(.5)
            h=0
            try: h=float(t.get('height','0').split()[0]) or float(t.get('building:levels','0'))*3.2
            except: pass
            rel=t.get('religion') or {'mosque':'muslim','temple':'hindu','church':'christian'}.get(t['building'],'')
            b.append([round(h,1),{'muslim':1,'hindu':2,'christian':3,'sikh':4,'jain':5,'buddhist':6}.get(rel,0),t.get('name:en') or t.get('name') or '']+q(list(Pn.exterior.coords)[:-1]))
        elif t.get('natural')=='water' or t.get('waterway')=='riverbank':
            try: Pn=Polygon(pts).buffer(0).intersection(bb).simplify(1.5)
            except: continue
            for l in(Pn.geoms if hasattr(Pn,'geoms') else [Pn]):
                if l.geom_type=='Polygon' and l.area>150: w.append(q(l.exterior.coords[:-1]))
        elif t.get('leisure') in('park','garden','pitch','playground') or t.get('landuse') in('grass','forest'):
            try: Pn=Polygon(pts).buffer(0).intersection(bb).simplify(1.5)
            except: continue
            for l in(Pn.geoms if hasattr(Pn,'geoms') else [Pn]):
                if l.geom_type=='Polygon' and l.area>150: g.append(q(l.exterior.coords[:-1]))
        elif t.get('railway') in('subway','light_rail') and t.get('service') not in('yard',):
            L=LineString(pts).intersection(bb).simplify(.8)
            for l in(L.geoms if hasattr(L,'geoms') else [L]):
                if l.geom_type=='LineString' and l.length>10: rail.append(q(l.coords))
    old='C' in d['l'] or name in('MGBS','Sultan Bazar','Osmania Medical College','Nampally','Gandhi Bhavan','Malakpet')
    rb=[]
    for q0 in r:
        w0=max(q0[0],4.6) if old and q0[2]>=6 else q0[0];co=q0[5:];rb.append(LineString(list(zip(co[::2],co[1::2]))).buffer(w0/2+(1.9 if q0[2]<=4 else .5),cap_style=2,join_style=2))
    ML=midline([LineString(list(zip(m0[::2],m0[1::2]))) for m0 in rail]) if rail else []
    big=[k for k,q0 in zip(rb,r) if q0[2]<=4 or 9<=q0[2]<=13]
    med=unary_union(big).buffer(9).buffer(-9.2) if big else Polygon()  # gap between two carriageways
    RL=[l.buffer(6.8,cap_style=2) for l in ML];O0=Point(0,0)
    if ML and 'S' not in d['l']:
        l=min(ML,key=lambda l:l.distance(O0));s0=l.project(O0);RL.append(substring(l,max(0,s0-72),min(l.length,s0+72)).buffer(12.5,cap_style=2))
    RU=unary_union(rb+[med]+RL) if rb else Polygon();rail=[q(l.coords) for l in ML];HT=heights(name);osm=[];bb2=box(-R-150,-R-150,R+150,R+150)
    nb=[]
    for z in b:
        Pz=Polygon(list(zip(z[3::2],z[4::2]))).buffer(0);osm.append(Pz)
        if z[1] or re.search('charminar|kaman|mecca|birla',z[2],re.I): nb.append(z);continue
        D0=Pz.difference(RU)
        for g0 in(D0.geoms if hasattr(D0,'geoms') else [D0]):
            if g0.geom_type!='Polygon': continue
            if not keep(Pz,g0): STAT['rm']+=1;continue
            h0=z[0] or round(hof(HT,g0),1);STAT['h' if h0 else 'nh']+=1
            nb.append([h0]+z[1:3]+q(list(g0.simplify(.4).exterior.coords)[:-1]))
    b=nb;tr=STRtree(osm) if osm else None;e=[];cand=[]
    for a in range(int((d['x']-(R+160)/kx)*200)-1,int((d['x']+(R+160)/kx)*200)+2):
        for bk in range(int((d['y']-(R+160)/110574)*200)-1,int((d['y']+(R+160)/110574)*200)+2):
            for i in mg.get((a,bk),()): cand.append(i)
    got=[];gi={}
    if 1:
        if 1:
            for i in sorted(cand):
                Pn=Polygon([f(p) for p in MS[i][1]]).buffer(0)
                if Pn.is_empty or Pn.area<18: continue
                cc=Pn.representative_point()
                if not bb2.contains(cc): continue
                if tr is not None:
                    hit=[osm[k] for k in tr.query(Pn)]
                    if hit: Pn=Pn.difference(unary_union(hit).buffer(.3))
                if Pn.is_empty: continue
                near=[got[k] for k in set(k for gx in range(int(Pn.bounds[0]//30),int(Pn.bounds[2]//30)+1) for gy in range(int(Pn.bounds[1]//30),int(Pn.bounds[3]//30)+1) for k in gi.get((gx,gy),()))]
                if near and not Pn.is_empty: Pn=Pn.difference(unary_union(near).buffer(.15 if i<NG else 1.2))
                if Pn.is_empty or Pn.area<18: continue
                got.append(Pn)
                for gx in range(int(Pn.bounds[0]//30),int(Pn.bounds[2]//30)+1):
                    for gy in range(int(Pn.bounds[1]//30),int(Pn.bounds[3]//30)+1): gi.setdefault((gx,gy),[]).append(len(got)-1)
                if not bb.contains(cc) and Pn.area<70: continue
                P0=Pn;Pn=Pn.difference(RU)
                for g0 in(Pn.geoms if hasattr(Pn,'geoms') else [Pn]):
                    g0=g0.buffer(-.5).buffer(.5) if i>=NG else g0
                    if g0.geom_type!='Polygon' or g0.area<16: continue
                    if not keep(P0,g0): STAT['rm']+=1;continue
                    far=not bb.contains(g0.representative_point())
                    for L0 in([g0] if far else lots(g0,name in IT)):
                        L0=L0.simplify(.7 if not far else 1.5)
                        if L0.geom_type!='Polygon' or L0.area<14: continue
                        co=[(round(px*5),round(py*5)) for px,py in list(L0.exterior.coords)[:-1]];h0=hof(HT,L0);STAT['h' if h0 else 'nh']+=1;z=[round(h0*2),co[0][0],co[0][1]]
                        for k in range(1,len(co)): z+=[co[k][0]-co[k-1][0],co[k][1]-co[k-1][1]]
                        e.append(z)
    poi=[]
    for x,y,t in P:
        p=f((x,y))
        if abs(p[0])<R-10 and abs(p[1])<R-10 and t.get('natural')!='tree':
            n=t.get('name:en') or t.get('name') or ''
            rel={'muslim':1,'hindu':2,'christian':3,'sikh':4,'jain':5,'buddhist':6}.get(t.get('religion',''),0) if t.get('amenity')=='place_of_worship' else 0
            if rel or n: poi.append([round(p[0],1),round(p[1],1),rel,n[:40],(t.get('shop') or t.get('amenity') or t.get('tourism') or t.get('office') or t.get('historic') or '')[:14]])
    out[name]=dict(l=d['l'],R=R,x=round(d['x'],5),y=round(d['y'],5),r=r,b=b,e=e,w=w,g=g,m=rail,p=poi,n=list(names))
    s=len(json.dumps(out[name],separators=(',',':')))
    tot+=s;print(name,d['l'],'roads',len(r),'bld',len(b),'sat',len(e),'water',len(w),'rail',len(rail),'poi',len(poi),'worship',{k:sum(1 for z in poi if z[2]==k)+sum(1 for z in b if z[1]==k) for k in range(1,7)},s>>10,'KB')
J=json.dumps(dict(lines=LN,d=out),separators=(',',':'),ensure_ascii=False).encode();open(_o.environ.get('OUT','osm/dist.json'),'wb').write(J);print(len(J)>>10,len(gzip.compress(J,9))>>10,'KB gz')

print(STAT)
