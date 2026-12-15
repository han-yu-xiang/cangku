"""One bounded fallback request to the official OSM map endpoint; converts actual XML to worker JSON."""
import json, urllib.request, xml.etree.ElementTree as ET, pathlib, sys, hashlib
root=pathlib.Path(__file__).resolve().parent/'assets'; root.mkdir(exist_ok=True)
if (root/'osm.json').exists(): print('OSM JSON already exists');sys.exit(0)
url='https://api.openstreetmap.org/api/0.6/map?bbox=121.2028,31.2828,121.2161,31.2938'
req=urllib.request.Request(url,headers={'User-Agent':'TongjiCampusV1/1.1 (local research prototype)'})
with urllib.request.urlopen(req,timeout=55) as r: raw=r.read(30*1024*1024+1)
if len(raw)>30*1024*1024: raise ValueError('OSM response exceeds limit')
doc=ET.fromstring(raw)
if doc.tag!='osm': raise ValueError('Invalid OSM XML')
tags=lambda x:{t.attrib['k']:t.attrib['v'] for t in x.findall('tag')}
nodes={int(n.attrib['id']):{'lat':float(n.attrib['lat']),'lon':float(n.attrib['lon'])} for n in doc.findall('node')}
ways={};elements=[]
for n in doc.findall('node'):
    t=tags(n);i=int(n.attrib['id'])
    if t: elements.append({'type':'node','id':i,**nodes[i],'tags':t})
for w in doc.findall('way'):
    i=int(w.attrib['id']);g=[nodes.get(int(n.attrib['ref'])) for n in w.findall('nd')];t=tags(w)
    if any(v is None for v in g):continue
    ways[i]=g
    if t:elements.append({'type':'way','id':i,'geometry':g,'tags':t})
for r in doc.findall('relation'):
    t=tags(r)
    if t.get('type')!='multipolygon':continue
    members=[{'type':'way','ref':int(m.attrib['ref']),'role':m.attrib.get('role',''),'geometry':ways.get(int(m.attrib['ref']))} for m in r.findall('member') if m.attrib.get('type')=='way']
    elements.append({'type':'relation','id':int(r.attrib['id']),'tags':t,'members':members})
b=sum(bool(e['tags'].get('building')) for e in elements);roads=sum(e['type']=='way' and bool(e['tags'].get('highway')) for e in elements)
if b<5 or roads<5:raise ValueError(f'Insufficient map coverage {b} buildings, {roads} roads')
(root/'osm.json').write_text(json.dumps({'elements':elements},ensure_ascii=False),encoding='utf8')
(root/'osm-source.json').write_text(json.dumps({'url':url,'sha256_xml':hashlib.sha256(raw).hexdigest(),'buildings':b,'roads':roads},indent=2))
print(f'Official OSM map: {b} buildings, {roads} roads')
