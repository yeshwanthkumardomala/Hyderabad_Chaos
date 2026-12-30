# second pass over the map data: clean water, medians, stadiums, roads and lakes beyond the edge
import pickle,json,gzip,math
from shapely.geometry import Polygon,LineString,box,Point,MultiPolygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
st,W,P,*_=pickle.load(open('osm/h.pkl','rb'));J=json.loads(gzip.open('osm/dist_v5b.gz').read())
HW=['motorway','trunk','primary','secondary','tertiary','unclassified','residential','living_street','service','pedestrian','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link','road']
WD=[16,12,11,9,7.5,6,5,4,3.5,7,7,7,7,6,6,5]
wt=[(Polygon(c).buffer(0),t) for c,t in W if len(c)>3 and (t.get('natural')=='water' or t.get('waterway')=='riverbank') and t.get('intermittent')!='yes']
sd=[(Polygon(c).buffer(0),t) for c,t in W if len(c)>3 and (t.get('leisure')=='stadium' or t.get('building') in('stadium','grandstand'))]
gr=[(Polygon(c).buffer(0),t) for c,t in W if len(c)>3 and (t.get('leisure') in('park','garden','pitch') or t.get('landuse') in('grass','forest','cemetery','recreation_ground') or t.get('natural') in('wood','scrub','grassland'))]
rd=[(LineString(c),HW.index(t['highway'])) for c,t in W if len(c)>1 and t.get('highway') in HW and (HW.index(t['highway'])<=5 or 10<=HW.index(t['highway'])<=13)]
Tw=STRtree([a for a,_ in wt]);Tg=STRtree([a for a,_ in gr]);Tr=STRtree([a for a,_ in rd]);Ts=STRtree([a for a,_ in sd])
from shapely.affinity import affine_transform
polys=lambda g:[p for p in(g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and not p.is_empty]
q=lambda c,k=1:[round(v,k) for p in c for v in p]
def ring(r): return q(list(r.coords)[:-1])
def enc(p): return [ring(p.exterior)]+[ring(i) for i in p.interiors]
tot=0
for n,d in J['d'].items():
    R=d['R'];F=R+700;k=111320*math.cos(math.radians(d['y']));m=[k,0,0,110574,-d['x']*k,-d['y']*110574]
    T=lambda g:affine_transform(g,m);bb=box(-R,-R,R,R);fb=box(-F,-F,F,F);geo=box(d['x']-F/k,d['y']-F/110574,d['x']+F/k,d['y']+F/110574)
    old=d['l'] and 'C' in d['l'] or n in('MGBS','Sultan Bazar','Osmania Medical College','Nampally','Gandhi Bhavan','Malakpet')
    # roads that stay on the ground: water is cleared under them, so they run on an embankment
    dry=[]
    for r in d['r']:
        L=LineString(list(zip(r[5::2],r[6::2])));w=max(r[0],4.6) if old and r[2]>=6 else r[0]
        if not(r[3] and r[2]<=13 and r[0]>=4): dry.append(L.buffer(w/2+(4.2 if r[2]<=4 else 2.6),cap_style=2,join_style=2))
    dry=unary_union(dry)
    lakes=[T(wt[i][0]).intersection(fb) for i in Tw.query(geo)];lakes=unary_union([p for p in lakes if p.area>240]) if lakes else Polygon()
    if n=='Tank Bund':  # Buddha rock
        c=((78.47496-d['x'])*k,(17.41558-d['y'])*110574);lakes=lakes.difference(Point(c).buffer(24,8))
    # islands mapped as parks inside the lake become land
    G=[T(gr[i][0]).intersection(fb) for i in Tg.query(geo)]
    for g in G:
        if lakes.area and g.area<9000 and 0<g.area and g.within(lakes.buffer(1)): lakes=lakes.difference(g.buffer(2))
    lk=lakes.difference(dry).buffer(-1.2,join_style=2).buffer(1.2,join_style=2).simplify(.8) if lakes.area else lakes
    lk=[p for p in polys(lk) if p.area>220];U=unary_union(lk) if lk else Polygon()
    d['w']=[enc(p) for g in lk for p in polys(g.intersection(bb).simplify(.3)) if p.area>120]
    d['wf']=[enc(p) for p in lk]
    # stadiums
    S=[];
    for i in Ts.query(geo):
        g=T(sd[i][0])
        if bb.contains(g.centroid) and g.area>7000 and not any(o.intersects(g) for o,_ in S): S.append((g,sd[i][1].get('name:en') or sd[i][1].get('name') or 'Stadium'))
    from shapely.affinity import scale
    S2=[]
    for g,nm in S:
        fr=max(polys(g.convex_hull.difference(unary_union([LineString(list(zip(r[5::2],r[6::2]))).buffer(r[0]/2+2) for r in d['r'] if r[2]<=8]))),key=lambda p:p.area,default=None)
        if fr is None: continue
        m0=fr.minimum_rotated_rectangle;c=fr.buffer(-min(12,(fr.area**.5)*.12));c=(c if not c.is_empty else fr).representative_point() if not m0.centroid.within(fr) else m0.centroid
        from shapely.affinity import translate
        m0=translate(m0,c.x-m0.centroid.x,c.y-m0.centroid.y);k=1
        if 'ndoor' in nm: k=min(1,(4200/m0.area)**.5)
        while k>.25 and scale(m0,k,k).difference(fr.buffer(1.5)).area>.13*scale(m0,k,k).area: k-=.04
        q0=scale(m0,k,k)
        if q0.area>1500: S2.append((q0,nm));print('  stadium',nm,round(q0.area),'k',round(k,2))
    S=S2
    su=unary_union([g.convex_hull.buffer(5) for g,_ in S]) if S else Polygon()
    d['s']=[[nm]+q(list(g.minimum_rotated_rectangle.exterior.coords)[:4]) for g,nm in S]
    # drop buildings in water or on a stadium
    kill=0
    def bad(p):
        c=p.representative_point();return (U.area and (p.intersection(U).area>.12*p.area)) or (su.area and su.contains(c))
    from shapely.ops import substring
    ML=[LineString(list(zip(m0[::2],m0[1::2]))) for m0 in d['m']];RS=[]
    if ML and 'S' not in d['l']:
        l=min(ML,key=lambda l:l.distance(Point(0,0)));s0=l.project(Point(0,0));RS=[substring(l,max(0,s0-90),min(l.length,s0+90))]
    b=[]
    for z in d['b']:
        p=Polygon(list(zip(z[3::2],z[4::2]))).buffer(0)
        if p.area and bad(p): kill+=1;continue
        b.append(z)
    e=[]
    for z in d['e']:
        x,y=z[1],z[2];c=[(x/5,y/5)]
        for i in range(3,len(z),2): x+=z[i];y+=z[i+1];c.append((x/5,y/5))
        p=Polygon(c).buffer(0)
        if p.area and (bad(p) or RS and min(l.distance(p.centroid) for l in RS)<18): kill+=1;continue
        e.append(z)
    d['b']=b;d['e']=e
    # parks: real shapes, never over water
    gg=[]
    for w in d['g']:
        for p in polys(Polygon(list(zip(w[::2],w[1::2]))).buffer(0).difference(U.buffer(.4) if U.area else Polygon()).difference(su).simplify(.5)):
            if p.area>60: gg.append(enc(p))
    d['g']=gg
    # gap between the two sides of a main road
    big=[LineString(list(zip(r[5::2],r[6::2]))).buffer(r[0]/2,cap_style=2,join_style=2) for r in d['r'] if (r[2]<=4 or 10<=r[2]<=13) and not r[3]]
    M=[];br=unary_union([LineString(list(zip(r[5::2],r[6::2]))).buffer(r[0]/2+3,cap_style=2) for r in d['r'] if r[3]] or [Polygon()])
    if big:
        u=unary_union(big);med=u.buffer(5.5).buffer(-5.6).difference(u.buffer(-.4)).difference(br).difference(U.buffer(1) if U.area else U)
        for p in polys(med.intersection(bb).simplify(.35)):
            if p.area>5 and p.area/p.length>.22: M.append(enc(p.buffer(0)) if p.is_valid else None)
    d['k']=[x for x in M if x]
    # main roads carry on past the edge
    X=[]
    for i in Tr.query(geo):
        L,c=rd[i];L=T(L).intersection(fb).difference(bb).simplify(1.5)
        for l in(L.geoms if hasattr(L,'geoms') else [L]):
            if l.geom_type=='LineString' and l.length>12: X.append([WD[c]]+q(l.coords,0))
    d['x2']=X
    s=len(json.dumps([d['w'],d['wf'],d['k'],d['x2'],d['s']]));tot+=s
    print(n,'water',len(d['w']),round(U.area),'islands',sum(len(a)-1 for a in d['wf']),'stadium',[x[0] for x in d['s']],'dropped',kill,'med',len(d['k']),'x',len(X),s>>10,'KB')
B=json.dumps(J,separators=(',',':'),ensure_ascii=False).encode();open('as/dist.gz','wb').write(gzip.compress(B,9));print(tot>>10,len(open('as/dist.gz','rb').read())>>10,'KB gz; before',len(open('osm/dist_v5.gz','rb').read())>>10)
