"""Download original authors' research archive locally and index the real frames.
Source images are not included in the public repository or republished.
"""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, sys, urllib.request
from collections import defaultdict
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'data';IMAGES=DATA/'image'
ID='1lCKlU1XAhBaLW5R3ttwevLY395pDLAAN'
REPO='https://raw.githubusercontent.com/tjiiv-cprg/Road-Intersection-Re-ID/master/'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def fetch(url,p):
    req=urllib.request.Request(url,headers={'User-Agent':'TongjiCampusReality/0.1 (local research)'})
    with urllib.request.urlopen(req,timeout=40) as r:p.write_bytes(r.read())
def archiver():
    for exe in ('7z','7zz','7z.exe'):
        x=shutil.which(exe)
        if x:return [x,'e','-y']
    for env in ('ProgramFiles','ProgramFiles(x86)'):
        p=Path(os.environ.get(env,''))/'7-Zip'/'7z.exe'
        if p.is_file():return [str(p),'e','-y']
    return None
def main():
    DATA.mkdir(exist_ok=True);IMAGES.mkdir(exist_ok=True)
    archive=DATA/'intersection_search_dwx.rar'
    if len(list(IMAGES.glob('*.jpeg')))<3340:
        cli=archiver()
        if not cli:sys.exit('7-Zip required. Install from https://www.7-zip.org/ and rerun.')
        if not archive.is_file() or archive.stat().st_size<500_000_000:
            subprocess.run([sys.executable,'-m','gdown',ID,'-O',str(archive)],check=True)
        # Flat extraction avoids archive-supplied directory traversal. Only JPEGs are extracted.
        subprocess.run(cli+[str(archive),'-o'+str(IMAGES),'-ir!*.jpeg'],check=True)
    from PIL import Image
    rows={};duplicates=0
    for name in ('data_campus_train.txt','data_campus_test.txt','data_campus_new.txt'):
        p=DATA/name
        if not p.exists():fetch(REPO+name,p)
        for line in p.read_text(encoding='utf8').splitlines():
            f=line.split()
            if len(f)!=4 or not all(v.isdigit() for v in f[1:]):continue
            filename=Path(f[0]).name
            if not re.fullmatch(r'\d{5}\.jpeg',filename):continue
            if filename in rows:
                if rows[filename]!=tuple(map(int,f[1:])):raise ValueError('Conflicting labels '+filename)
                duplicates+=1
            rows[filename]=tuple(map(int,f[1:]))
    groups=defaultdict(lambda:defaultdict(list));counts=defaultdict(int)
    for name,(intersection,attribute,global_id) in sorted(rows.items()):
        p=IMAGES/name
        if not p.is_file():continue
        with Image.open(p) as im:
            if abs(im.width/im.height-2)>.02:continue
            im.verify()
        groups[intersection][global_id].append({'file':name,'attribute':attribute});counts[intersection]+=1
    data={'source':'Campus Intersection dataset; Xiong et al., Sensors 2020, 20(22), 6515','citation':'https://doi.org/10.3390/s20226515','repository':'https://github.com/tjiiv-cprg/Road-Intersection-Re-ID','download':'https://drive.google.com/file/d/'+ID+'/view','archive_sha256':digest(archive) if archive.exists() else None,'image_count':sum(counts.values()),'intersection_count':len(groups),'source_label_duplicates':duplicates,'camera_pose_verified':False,'groups':[{'id':i,'count':counts[i],'positions':[{'id':g,'frames':f} for g,f in sorted(ps.items())]} for i,ps in sorted(groups.items())]}
    if data['image_count']<3000 or len(groups)!=8:raise ValueError('Incomplete dataset: '+str(counts))
    (DATA/'index.json.tmp').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8');(DATA/'index.json.tmp').replace(DATA/'index.json')
    print('Indexed',data['image_count'],'real panoramas; intersections',len(groups))
if __name__=='__main__':main()
