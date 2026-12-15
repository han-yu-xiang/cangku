"""Retrieve a small, georeferenced 2026 vegetation evidence grid from public Sentinel-2.
Use cloud-screened local observations; not a map of individual trees or hard surface boundaries.
"""
from pathlib import Path
import json,hashlib,urllib.request
import numpy as np
import rasterio
from rasterio.warp import transform_bounds,reproject,Resampling
from rasterio.windows import from_bounds,Window
from rasterio.transform import from_bounds as grid_transform
BBOX=(121.2028,31.2828,121.2161,31.2938)
W,H=160,132
T=grid_transform(*BBOX,W,H)
ROOT=Path(__file__).resolve().parent/'assets';ROOT.mkdir(exist_ok=True)
API='https://earth-search.aws.element84.com/v1/search'
def search(collection):
    payload={'collections':[collection],'bbox':list(BBOX),'datetime':'2026-09-01T00:00:00Z/2026-12-14T23:59:59Z','limit':80,'query':{'eo:cloud_cover':{'lt':45}}}
    req=urllib.request.Request(API,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'TongjiCampusResearch/2.0'})
    with urllib.request.urlopen(req,timeout=40) as r:return json.load(r)['features']
def getasset(item,keys):
    for k in keys:
        a=item['assets'].get(k)
        if a and a['href'].lower().endswith(('.tif','.tiff')):return k,a
    raise ValueError('missing cloud-optimized asset '+str(keys))
def read(a,mode):
    href=a['href']
    if href.startswith('s3://'):
        bucket,key=href[5:].split('/',1);href='https://'+bucket+'.s3.amazonaws.com/'+key
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='40',GDAL_HTTP_MAX_RETRY='1',AWS_NO_SIGN_REQUEST='YES'):
        with rasterio.open(href) as src:
            bounds=transform_bounds('EPSG:4326',src.crs,*BBOX,densify_pts=21)
            f=from_bounds(*bounds,src.transform)
            win=Window(np.floor(f.col_off)-2,np.floor(f.row_off)-2,np.ceil(f.width)+5,np.ceil(f.height)+5).intersection(Window(0,0,src.width,src.height))
            arr=src.read(1,window=win).astype('float32')
            dest=np.full((H,W),np.nan,dtype='float32')
            reproject(arr,dest,src_transform=src.window_transform(win),src_crs=src.crs,src_nodata=0,dst_transform=T,dst_crs='EPSG:4326',dst_nodata=np.nan,resampling=mode)
            return dest
def reflectance(a,item):
    b=(a.get('raster:bands') or [{}])[0]
    scale=float(b.get('scale',.0001));offset=float(b.get('offset',0))
    if item['properties'].get('earthsearch:boa_offset_applied') is True:offset=0
    return read(a,Resampling.bilinear)*scale+offset
def main():
    candidates=[]
    for collection in ('sentinel-2-c1-l2a','sentinel-2-l2a'):
        try:candidates.extend(search(collection))
        except Exception as e:print(collection,str(e),flush=True)
        if candidates:break
    candidates=sorted(candidates,key=lambda x:x['properties']['datetime'],reverse=True)
    print('candidate scenes:',len(candidates),flush=True)
    observations=[];records=[];fail=[]
    for item in candidates[:18]:
        try:
            ks,sc=getasset(item,['scl']);kr,r=getasset(item,['red']);kn,n=getasset(item,['nir','nir08','nir08a'])
            scl=read(sc,Resampling.nearest);valid=np.isin(scl,[4,5,6])
            coverage=float(valid.mean())
            if coverage<.92:
                fail.append({'id':item['id'],'local_clear_fraction':coverage});continue
            R=reflectance(r,item);N=reflectance(n,item)
            valid&=np.isfinite(R)&np.isfinite(N)&(R>=0)&(N>=0)&(R+N>.015)
            ndvi=np.full((H,W),np.nan,dtype='float32');ndvi[valid]=np.clip((N[valid]-R[valid])/(N[valid]+R[valid]),-1,1)
            coverage=float(np.isfinite(ndvi).mean())
            if coverage<.9:continue
            observations.append(ndvi);records.append({'id':item['id'],'date':item['properties']['datetime'],'collection':item.get('collection'),'local_valid_fraction':coverage,'cloud_tile_percent':item['properties'].get('eo:cloud_cover'),'assets':{kr:r['href'],kn:n['href'],ks:sc['href']}})
            print('accepted:',records[-1]['id'],coverage,flush=True)
            if len(observations)==3:break
        except Exception as e:fail.append({'id':item['id'],'reason':str(e)[:500]});print('skip',item['id'],str(e)[:300],flush=True)
    if not observations:raise RuntimeError('No sufficiently clear Sentinel-2 scene available')
    stack=np.stack(observations);a=np.nanmedian(stack,axis=0)
    # integer quantized NDVI 0..200 represents -1..1; -999 is no observation
    quant=np.where(np.isfinite(a),np.rint(np.nan_to_num(a)*100)+100,-999).astype(np.int16)
    out={'bounds':BBOX,'width':W,'height':H,'encoding':'NDVI*100+100; -999 missing','ndvi':quant.ravel().tolist(),'source':'Contains modified Copernicus Sentinel data 2026, via Element 84 Earth Search','observations':records,'valid_fraction':float(np.isfinite(a).mean()),'median_ndvi':float(np.nanmedian(a)),'vegetation_fraction_ndvi_over_035':float(np.sum(a>.35)/np.sum(np.isfinite(a))),'sha256':hashlib.sha256(quant.tobytes()).hexdigest(),'failed_scenes':fail}
    (ROOT/'sentinel-2026.json').write_text(json.dumps(out,separators=(',',':')))
    print(json.dumps({k:v for k,v in out.items() if k!='ndvi'}),flush=True)
if __name__=='__main__':main()
