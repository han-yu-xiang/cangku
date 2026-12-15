"""Optional COLMAP sparse-SfM feasibility gate for licensed local perspective photos.
Requires COLMAP executable on PATH. Does not treat a panorama or unregistered model as a georeferenced mesh.
"""
from pathlib import Path
import argparse, json, shutil, subprocess, sys
def main():
    ap=argparse.ArgumentParser();ap.add_argument('images',type=Path);ap.add_argument('--output',type=Path,default=Path('reconstruction'));args=ap.parse_args()
    images=[p for p in args.images.rglob('*') if p.suffix.lower() in {'.jpg','.jpeg','.png'}]
    if len(images)<12:sys.exit('At least 12 overlapping perspective photos are required.')
    colmap=shutil.which('colmap')
    if not colmap:sys.exit('COLMAP not installed: https://colmap.github.io/install.html')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True);db=out/'database.db';sparse=out/'sparse';sparse.mkdir(exist_ok=True)
    if db.exists() or any(sparse.iterdir()):sys.exit('Use a new --output directory.')
    subprocess.run([colmap,'feature_extractor','--database_path',str(db),'--image_path',str(args.images.resolve()),'--ImageReader.single_camera','0'],check=True)
    subprocess.run([colmap,'exhaustive_matcher','--database_path',str(db)],check=True)
    subprocess.run([colmap,'mapper','--database_path',str(db),'--image_path',str(args.images.resolve()),'--output_path',str(sparse)],check=True)
    models=[]
    for model in sparse.iterdir():
        if not model.is_dir():continue
        p=out/('txt_'+model.name);p.mkdir(exist_ok=True)
        subprocess.run([colmap,'model_converter','--input_path',str(model),'--output_path',str(p),'--output_type','TXT'],check=True)
        count=0
        f=p/'images.txt'
        if f.exists():
            for line in f.read_text(encoding='utf8').splitlines():
                if line.startswith('# Number of images:'):count=int(line.split(':')[1].split(',')[0]);break
        models.append({'model':model.name,'registered_images':count,'fraction':count/len(images)})
    report={'input_images':len(images),'models':models,'best_fraction':max((m['fraction'] for m in models),default=0),'georeferenced':False,'dense_reconstruction':False}
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report,indent=2))
    if report['best_fraction']<.65:sys.exit('Sparse coverage below 65%; do not proceed to dense mesh/3DGS.')
if __name__=='__main__':main()
