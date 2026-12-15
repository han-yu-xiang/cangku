"""Download Overture buildings and enrich OSM only on strong footprint overlap.
Install: python -m pip install overturemaps shapely>=2
"""
from pathlib import Path
import argparse, json, math, subprocess, shutil, sys
from shapely.geometry import Polygon, shape
from shapely.strtree import STRtree
ASSETS=Path(__file__).resolve().parent/'assets'
BBOX='121.2028,31.2828,121.2161,31.2938'
def safe_poly(e):
    try:
        p=Polygon([(v['lon'],v['lat']) for v in e['geometry']], [[(v['lon'],v['lat']) for v in h] for h in e.get('holes',[])])
        return p if p.is_valid and not p.is_empty and p.area>0 else None
    except (KeyError,TypeError,ValueError):return None
def fuse(osm,features):
    candidates=[]
    for f in features:
        try:
            p=shape(f['geometry'])
            if p.geom_type in ('Polygon','MultiPolygon') and p.is_valid and p.area>0:candidates.append((p,f))
        except Exception:continue
    tree=STRtree([x[0] for x in candidates])
    out=json.loads(json.dumps(osm));report={'features':len(candidates),'matched':0,'height_added':0,'levels_added':0,'unmatched':0,'matches':[]}
    for e in out.get('elements',[]):
        if not isinstance(e,dict):continue
        tags=e.get('tags') or {}
        if not tags.get('building') or tags.get('building')=='no' or tags.get('building:part'):continue
        p=safe_poly(e)
        if p is None:continue
        scored=[]
        for i in tree.query(p,predicate='intersects'):
            q,f=candidates[int(i)];union=p.union(q).area
            if union:scored.append((p.intersection(q).area/union,f))
        scored.sort(key=lambda t:t[0],reverse=True)
        if not scored or scored[0][0]<.72 or len(scored)>1 and scored[0][0]-scored[1][0]<.08:
            report['unmatched']+=1;continue
        iou,f=scored[0];prop=f.get('properties',{});added=[];h=prop.get('height');n=prop.get('num_floors')
        if not tags.get('height') and isinstance(h,(int,float)) and math.isfinite(h) and 2<=h<=200:
            tags['height']=str(h);tags['source:height']='Overture Maps';report['height_added']+=1;added.append('height')
        if not tags.get('building:levels') and isinstance(n,(int,float)) and math.isfinite(n) and 1<=n<=60 and float(n).is_integer():
            tags['building:levels']=str(int(n));tags['source:building:levels']='Overture Maps';report['levels_added']+=1;added.append('building:levels')
        e['tags']=tags;report['matched']+=1;report['matches'].append({'osm':e.get('id'),'overture':f.get('id') or prop.get('id'),'iou':round(iou,4),'added':added,'sources':prop.get('sources',[])})
    return out,report
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--osm',type=Path,default=ASSETS/'osm.json');ap.add_argument('--geojson',type=Path,default=ASSETS/'overture.geojson');ap.add_argument('--no-download',action='store_true');args=ap.parse_args()
    if not args.osm.is_file():sys.exit('Missing OSM; run npm run assets first.')
    ASSETS.mkdir(exist_ok=True)
    if not args.no_download:
        cli=shutil.which('overturemaps')
        if not cli:sys.exit('Install overturemaps: python -m pip install overturemaps shapely')
        subprocess.run([cli,'download','--bbox='+BBOX,'-f','geojson','--type=building','-o',str(args.geojson)],check=True)
    src=json.loads(args.osm.read_text(encoding='utf8'));geo=json.loads(args.geojson.read_text(encoding='utf8'))
    if geo.get('type')!='FeatureCollection':sys.exit('Expected GeoJSON FeatureCollection')
    out,report=fuse(src,geo['features']);(ASSETS/'osm-fused.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8');(ASSETS/'fusion-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print({k:v for k,v in report.items() if k!='matches'})
if __name__=='__main__':main()
