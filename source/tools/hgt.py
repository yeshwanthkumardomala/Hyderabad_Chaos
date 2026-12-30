import json,os,math,numpy as np,rasterio
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
from pyproj import Transformer
from concurrent.futures import ThreadPoolExecutor
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MAX_RETRY='5',GDAL_HTTP_RETRY_DELAY='2',GDAL_CACHEMAX='600')
if not os.environ.get('CURL_CA_BUNDLE') and os.path.exists('/root/.ccr/ca-bundle.crt'): os.environ['CURL_CA_BUNDLE']='/root/.ccr/ca-bundle.crt'
M=json.load(open('ht/3b_EPSG_32644_2023_06_30.json'));P=M['uriPrefix'].replace('gs://','/vsicurl/https://storage.googleapis.com/');T=[]
for ts in M['tilesets']:
    for s in ts['sources']:
        a=s.get('affineTransform');d=s.get('dimensions')
        if a and d: T.append((P+s['uris'][0],a['translateX'],a['translateY'],a['translateX']+a['scaleX']*d['width'],a['translateY']+a['scaleY']*d['height']))
tr=Transformer.from_crs(4326,32644,always_xy=True)
D=json.load(open('osm/dist.json'))['d'];N=1200  # ~1 m grid, 1.2 km
def one(n):
    f=f'ht/{n}.npy'
    if os.path.exists(f): return n,'cached'
    x,y=tr.transform(D[n]['x'],D[n]['y']);b=(x-600,y-600,x+600,y+600);O=np.zeros((2,N,N),'f4');c=0
    for u,x0,y1,x1,y0 in T:
        if x1<=b[0] or x0>=b[2] or y1<=b[1] or y0>=b[3]: continue
        q=(max(b[0],x0),max(b[1],y0),min(b[2],x1),min(b[3],y1))
        with rasterio.open(u) as r:
            if c==0 and n=='Dilsukh Nagar': print(r.count,r.descriptions,r.dtypes,r.overviews(1),r.crs,r.nodata)
            de=[ (s or '').lower() for s in r.descriptions];hi=next((i+1 for i,s in enumerate(de) if 'height' in s),1);pi=next((i+1 for i,s in enumerate(de) if 'presence' in s),min(3,r.count))
            w=int(round(q[2]-q[0]));h=int(round(q[3]-q[1]))
            if w<1 or h<1: continue
            A=r.read([hi,pi],window=from_bounds(*q,r.transform),out_shape=(2,h,w),resampling=Resampling.average)
        X=int(round(q[0]-b[0]));Y=int(round(b[3]-q[3]));A=A[:,:N-Y,:N-X];O[:,Y:Y+A.shape[1],X:X+A.shape[2]]=np.maximum(O[:,Y:Y+A.shape[1],X:X+A.shape[2]],np.nan_to_num(A));c+=1
    np.save(f,O);return n,c,float(np.percentile(O[0][O[1]>.4],50)) if (O[1]>.4).any() else None,float(O[0].max()),float(O[1].max())
print(one('Dilsukh Nagar'))
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(one,list(D)): print(r,end=' ')
