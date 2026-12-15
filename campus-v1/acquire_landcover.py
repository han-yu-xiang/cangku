"""Acquire a small 10m WorldCover 2021 V200 window, not a fabricated aerial texture.
Use only as coarse vegetation evidence; OSM polygons/roads remain authoritative."""
import json, pathlib, collections, hashlib
import rasterio
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
root=pathlib.Path(__file__).resolve().parent/'assets';root.mkdir(exist_ok=True)
url='https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N30E120_Map.tif'
west,south,east,north=121.2028,31.2828,121.2161,31.2938
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='40',GDAL_HTTP_MAX_RETRY='1'):
    with rasterio.open(url) as src:
        if src.crs.to_epsg()!=4326: raise ValueError('unexpected CRS')
        win=from_bounds(west,south,east,north,src.transform)
        a=src.read(1,window=win,out_shape=(132,160),resampling=Resampling.nearest)
classes=collections.Counter(int(v) for v in a.ravel())
if not any(k in classes for k in (10,20,30,50,80)):raise ValueError('No valid landcover classes')
report={'source':url,'license':'CC BY 4.0','attribution':'ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium','year':2021,'bounds':[west,south,east,north],'width':160,'height':132,'classes':a.ravel().astype(int).tolist(),'counts':dict(classes),'sha256':hashlib.sha256(a.tobytes()).hexdigest()}
(root/'landcover.json').write_text(json.dumps(report,separators=(',',':')),encoding='utf8')
print('WorldCover classes:',dict(classes))
