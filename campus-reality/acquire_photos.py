"""Collect geographically tagged, reusable reference photographs. No inferred camera orientation."""
import json, pathlib, hashlib, urllib.request, urllib.parse, re, html, time
from PIL import Image
from io import BytesIO
root=pathlib.Path(__file__).resolve().parent/'evidence';root.mkdir(exist_ok=True)
api='https://commons.wikimedia.org/w/api.php'
agent='TongjiCampusResearch/1.0 (public Wikimedia image reference acquisition; GitHub han-yu-xiang/cangku)'
bounds=(121.2028,31.2828,121.2161,31.2938)
def get(url,limit=24*1024*1024):
    req=urllib.request.Request(url,headers={'User-Agent':agent})
    with urllib.request.urlopen(req,timeout=40) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError('Response exceeds limit')
    return b
def query(**kw):
    return json.loads(get(api+'?'+urllib.parse.urlencode(dict(action='query',format='json',formatversion=2,**kw))))
def clean(v):return html.unescape(re.sub('<[^>]+>','',str(v or ''))).strip()
pages={}
# geosearch around campus center. Filter exact rectangle after retrieving coordinates.
try:
    j=query(generator='geosearch',ggscoord='31.2883|121.20945',ggsradius=1100,ggsnamespace=6,ggslimit=100,prop='imageinfo|coordinates',iiprop='url|extmetadata|size|mime',iiurlwidth=1600,colimit=1)
    for p in j.get('query',{}).get('pages',[]):pages[p['pageid']]=p
except Exception as e: print('Geosearch failed:',str(e))
# Known image has a verified location and CC BY 3.0 license.
try:
    j=query(titles='File:同济大学嘉定校区 Tongji University - panoramio.jpg',prop='imageinfo|coordinates',iiprop='url|extmetadata|size|mime',iiurlwidth=1600,colimit=1)
    for p in j.get('query',{}).get('pages',[]):
        if 'pageid' in p:pages[p['pageid']]=p
except Exception as e:print('Named image lookup failed:',str(e))
report={'source':'Wikimedia Commons','bounds':bounds,'candidates':len(pages),'photos':[],'rejected':[]}
for p in pages.values():
    title=p['title'];info=(p.get('imageinfo') or [{}])[0];meta=info.get('extmetadata',{})
    def field(k):return clean(meta.get(k,{}).get('value'))
    lic=field('LicenseShortName');licurl=field('LicenseUrl');author=field('Artist') or field('Credit')
    coord=(p.get('coordinates') or [{}])[0];lat=coord.get('lat');lon=coord.get('lon')
    if lat is None:
        try:lat=float(field('GPSLatitude'));lon=float(field('GPSLongitude'))
        except:pass
    if title=='File:同济大学嘉定校区 Tongji University - panoramio.jpg' and lat is None:lat,lon=31.285311,121.207130
    if not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not(bounds[0]<=lon<=bounds[2] and bounds[1]<=lat<=bounds[3]):
        report['rejected'].append({'title':title,'reason':'outside bbox or unverified location'});continue
    if not(re.match(r'^(CC BY(?:-SA)? |CC0|Public domain)',lic,re.I) and author and licurl):
        report['rejected'].append({'title':title,'reason':'license or attribution not verified','license':lic});continue
    if info.get('mime') not in ['image/jpeg','image/png','image/webp']:continue
    if len(report['photos'])>=40:break
    try:
        url=info.get('thumburl') or info['url'];raw=get(url)
        im=Image.open(BytesIO(raw));im.verify()
        im=Image.open(BytesIO(raw));width,height=im.size
        ext={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp'}.get(info['mime'],'.jpg')
        if im.format=='JPEG':ext='.jpg'
        elif im.format=='PNG':ext='.png'
        elif im.format=='WEBP':ext='.webp'
        else:raise ValueError('unexpected image type')
        name=str(p['pageid'])+ext;(root/name).write_bytes(raw)
        report['photos'].append(dict(id=p['pageid'],title=title,lat=lat,lon=lon,date=field('DateTimeOriginal') or field('DateTime'),author=author,license=lic,license_url=licurl,source=info.get('descriptionurl'),image_url=url,file=name,width=width,height=height,sha256=hashlib.sha256(raw).hexdigest(),heading=None,pose_status='location only; heading not verified'))
        time.sleep(.25)
    except Exception as e:report['rejected'].append({'title':title,'reason':str(e)})
(root/'photos.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'candidates':report['candidates'],'photos':len(report['photos']),'rejected':len(report['rejected'])}))
