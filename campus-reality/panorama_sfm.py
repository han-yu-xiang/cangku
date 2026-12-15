"""Real-data SfM pilot: perspective projections from campus spherical photos.
No GPS or absolute scale is invented. Metrics only are exported by public CI."""
from pathlib import Path
from collections import defaultdict,Counter
import argparse, hashlib, json, math, re, sys, urllib.request
import numpy as np
import cv2
import pycolmap

def projection_maps(w,h,side=512,yaw=0,fov=100):
    f=side/(2*math.tan(math.radians(fov)/2))
    x,y=np.meshgrid((np.arange(side,dtype=np.float32)+.5-side/2)/f,(np.arange(side,dtype=np.float32)+.5-side/2)/f)
    a=math.radians(yaw);X=math.cos(a)*x+math.sin(a);Z=-math.sin(a)*x+math.cos(a)
    lon=np.arctan2(X,Z);lat=np.arctan2(-y,np.hypot(X,Z))
    mx=((lon/(2*np.pi)+.5)*w-.5)%w
    my=np.clip((.5-lat/np.pi)*h-.5,0,h-1)
    return mx.astype(np.float32),my.astype(np.float32),f

def main():
    ap=argparse.ArgumentParser();ap.add_argument('dataset',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--labels',type=Path,required=True);ap.add_argument('--intersection',type=int,default=0);ap.add_argument('--per-group',type=int,default=2);ap.add_argument('--side',type=int,default=512);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);images=a.out/'perspective';images.mkdir(exist_ok=True);sparse=a.out/'sparse';sparse.mkdir(exist_ok=True)
    if any(images.iterdir()) or (a.out/'database.db').exists():raise RuntimeError('Use a fresh output directory')
    paths={p.name:p for p in a.dataset.rglob('*.jpeg')};paths.update({p.name:p for p in a.dataset.rglob('*.jpg')})
    groups=defaultdict(list)
    for line in a.labels.read_text(encoding='utf8').splitlines():
        v=line.split()
        if len(v)!=4 or not v[1].isdigit() or int(v[1])!=a.intersection:continue
        name=Path(v[0]).name
        if name in paths:groups[int(v[3])].append(name)
    selected=[]
    for g,names in sorted(groups.items()):
        names=sorted(set(names));ids=np.linspace(.15*(len(names)-1),.85*(len(names)-1),a.per_group).round().astype(int)
        selected.extend((g,names[i]) for i in sorted(set(ids)))
    if len(selected)<8:raise RuntimeError('Insufficient input positions')
    seen=set();dims=Counter();manifest=[];maps={};f=a.side/(2*math.tan(math.radians(100)/2))
    for g,name in selected:
        raw=paths[name].read_bytes();digest=hashlib.sha256(raw).hexdigest()
        if digest in seen:continue
        seen.add(digest);img=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_COLOR)
        if img is None:continue
        h,w=img.shape[:2];dims[f'{w}x{h}']+=1
        if abs(w/h-2)>.02:continue
        for yaw in (0,90,180,270):
            k=w,h,yaw
            if k not in maps:maps[k]=projection_maps(w,h,a.side,yaw)[:2]
            view=cv2.remap(img,*maps[k],cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
            output=f'{Path(name).stem}_yaw{yaw:03}.jpg'
            cv2.imwrite(str(images/output),view,[cv2.IMWRITE_JPEG_QUALITY,96])
            manifest.append({'image':output,'source':name,'global_id':g,'yaw_relative_deg':yaw,'sha256_source':digest})
    report={'dataset_files':len(paths),'intersection_id':a.intersection,'groups':len(groups),'selected_panorama_count':len({m['source'] for m in manifest}),'dimensions':dict(dims),'perspective_images':len(manifest),'side':a.side,'fov_deg':100,'focal_px':f,'pycolmap':pycolmap.__version__,'georeferenced':False,'metric_scale':False,'dense_mesh':False,'models':[],'stage':'prepared','manifest':manifest}
    def save():
        (a.out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        print(json.dumps({k:v for k,v in report.items() if k!='manifest'}),flush=True)
    save()
    if len(manifest)<24:raise RuntimeError('Not enough perspective images')
    db=str(a.out/'database.db')
    reader=pycolmap.ImageReaderOptions(camera_params=f'{f},{f},{a.side/2},{a.side/2}')
    kwargs=dict(camera_mode=pycolmap.CameraMode.SINGLE,reader_options=reader,device=pycolmap.Device.cpu)
    doc=pycolmap.extract_features.__doc__ or ''
    if 'camera_model:' in doc:kwargs['camera_model']='PINHOLE'
    else:reader.camera_model='PINHOLE'
    if 'sift_options' in doc:
        opt=pycolmap.SiftExtractionOptions();opt.max_num_features=2500;opt.num_threads=4;kwargs['sift_options']=opt
    elif 'extraction_options' in doc:
        cls=getattr(pycolmap,'FeatureExtractionOptions',None)
        if cls:
            opt=cls();
            if hasattr(opt,'num_threads'):opt.num_threads=4
            if hasattr(opt,'sift') and opt.sift is not None:opt.sift.max_num_features=2500
            kwargs['extraction_options']=opt
    pycolmap.extract_features(db,str(images),**kwargs);report['stage']='features';save()
    matchkw={'device':pycolmap.Device.cpu}
    if hasattr(pycolmap,'FeatureMatchingOptions'):
        mo=pycolmap.FeatureMatchingOptions()
        if hasattr(mo,'num_threads'):mo.num_threads=4
        matchkw['matching_options']=mo
    pycolmap.match_exhaustive(db,**matchkw);report['stage']='matched';save()
    options=pycolmap.IncrementalPipelineOptions();options.min_model_size=4;options.ba_refine_focal_length=False;options.ba_refine_extra_params=False;options.num_threads=4
    if hasattr(options,'max_runtime_seconds'):options.max_runtime_seconds=180
    if hasattr(options,'random_seed'):options.random_seed=0
    models=pycolmap.incremental_mapping(db,str(images),str(sparse),options=options)
    for k,m in models.items():
        names=[m.images[i].name for i in m.reg_image_ids()]
        orig={n.split('_yaw')[0] for n in names}
        pts=m.num_points3D()
        tracks=[p.track.length() for p in m.points3D.values()]
        report['models'].append({'model_id':int(k),'registered_views':m.num_reg_images(),'unique_source_panoramas':len(orig),'points3D':pts,'mean_track_length':float(np.mean(tracks)) if tracks else None,'mean_reprojection_error_px':float(m.compute_mean_reprojection_error()),'registered_names':names})
        if hasattr(m,'export_PLY'):m.export_PLY(str(a.out/f'cloud_{k}.ply'))
    report['stage']='sfm_complete'
    report['best_registered_fraction']=max((m['registered_views']/len(manifest) for m in report['models']),default=0)
    report['best_source_fraction']=max((m['unique_source_panoramas']/report['selected_panorama_count'] for m in report['models']),default=0)
    save()

if __name__=='__main__':main()
