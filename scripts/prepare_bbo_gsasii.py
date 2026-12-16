"""Export original BBO-Rietveld inputs to GSAS-II-compatible files.
No refinement, smoothing, interpolation, background subtraction or synthetic inputs.
"""
import hashlib
import json
import pathlib
import shutil
import tempfile
import traceback
import urllib.request
import numpy as np
from GSASII import GSASIIscriptable as G2sc

BASE = "https://raw.githubusercontent.com/quantumbeam/BBO-Rietveld/master/data/"
FILES = {
    "Y2O3/Y2O3.csv": "ebf99403d5bac3e9348095a704ebf574fb88cd39",
    "Y2O3/Y2O3.cif": "9f5527fba54f1858c8fe411253ffff07d169e729",
    "Y2O3/INST_XRY.PRM": "c56dde5f26137b45789172ac074d4dcb5e31ee73",
    "DSMO/DSMO_init.gpx": "3d5e04caa95e5a18343937baa4570d319edd3d2a",
    "LiCoO2/LiCoO2_init.gpx": "d8667bbf835f0830bac1fda675fda4138cff6419",
}
RANGES = {"Y2O3": [15,150], "DSMO":[15,100], "LiCoO2":[16,136]}
OUT = pathlib.Path("BBO_GSASII").resolve()
OUT.mkdir(exist_ok=True)
def json_default(x):
    if hasattr(x,"tolist"): return x.tolist()
    if hasattr(x,"item"): return x.item()
    return str(x)
def dump(p,x):
    p.write_text(json.dumps(x,default=json_default,indent=2,ensure_ascii=False))
def download(src):
    for rel,sha in FILES.items():
        p=src/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        req=urllib.request.Request(BASE+rel,headers={"User-Agent":"GSAS-II-benchmark"})
        with urllib.request.urlopen(req,timeout=90) as r: b=r.read()
        actual=hashlib.sha1(("blob "+str(len(b))).encode()+b"\0"+b).hexdigest()
        if actual!=sha: raise ValueError(f"Git blob hash mismatch: {rel} {actual}")
        p.write_bytes(b)
        print("Verified",rel,sha,flush=True)
def export(name,src,tmp):
    d=OUT/name
    d.mkdir(exist_ok=True)
    if name=="Y2O3":
        p=G2sc.G2Project(newgpx=str(tmp/(name+"_source.gpx")))
        h=p.add_powder_histogram(str(src/name/"Y2O3.csv"),str(src/name/"INST_XRY.PRM"))
        ph=p.add_phase(str(src/name/"Y2O3.cif"),phasename=name,histograms=[h])
        raw=np.loadtxt(src/name/"Y2O3.csv")
        shutil.copyfile(src/name/"INST_XRY.PRM",d/(name+".prm"))
    else:
        gpx=tmp/(name+"_source.gpx")
        shutil.copyfile(src/name/(name+"_init.gpx"),gpx)
        # Original author GPX is hash-verified before deserialization.
        p=G2sc.G2Project(gpxfile=str(gpx))
        h,ph=p.histograms()[0],p.phases()[0]
    assert len(p.histograms())==len(p.phases())==1
    inst=h.data["Instrument Parameters"][0]
    assert "X" in inst["Type"][1],inst["Type"]
    # Follow original BBO notebooks, which set these two items before refinement.
    if "I(L2)/I(L1)" in inst: inst["I(L2)/I(L1)"]=[0.5,0.5,0]
    for a in ph.data["Atoms"]: a[9]="I"
    x,y,w=[np.asarray(h.getdata(k),dtype=float) for k in ("X","Yobs","Yweight")]
    assert x.ndim==y.ndim==w.ndim==1 and len(x)==len(y)==len(w)>1
    assert all(np.isfinite(a).all() for a in (x,y,w))
    assert np.all(np.diff(x)>0) and np.all(w>=0)
    if name=="Y2O3":
        np.testing.assert_allclose(x,raw[:,0],atol=1e-10,rtol=0)
        np.testing.assert_allclose(y,raw[:,1],atol=1e-10,rtol=0)
    # Preserve original weights in a sidecar; third XYE column is standard deviation.
    good=w>0
    sigma=np.ones_like(w)
    sigma[good]=1/np.sqrt(w[good])
    sigma[(~good)&(y>0)]=1e150
    np.savez(d/"observed.npz",two_theta=x,intensity=y,weight=w)
    np.savetxt(d/(name+".xye"),np.column_stack([x,y,sigma]),fmt="%.17g")
    ph.export_CIF(str(d/(name+".cif")),quickmode=True)
    h.SaveProfile(str(d/(name+".instprm")))
    dump(d/"initial_model.json",{"source_cell":ph.data["General"]["Cell"],
        "space_group":ph.data["General"]["SGData"]["SpGrp"],
        "atoms":ph.data["Atoms"],"instrument_parameters":h.data["Instrument Parameters"],
        "sample_parameters":h.data.get("Sample Parameters"),"limits":h.data.get("Limits"),
        "paper_final_range_deg":RANGES[name],"source_initialization":"author notebooks: Kalpha2/Kalpha1=0.5 where present, isotropic ADP"})
    p2=G2sc.G2Project(newgpx=str(tmp/(name+"_check.gpx")))
    h2=p2.add_powder_histogram(str(d/(name+".xye")),str(d/(name+".instprm")))
    ph2=p2.add_phase(str(d/(name+".cif")),phasename=name,histograms=[h2])
    np.testing.assert_allclose(h2.getdata("X"),x,rtol=0,atol=1e-10)
    np.testing.assert_allclose(h2.getdata("Yobs"),y,rtol=0,atol=1e-10)
    w2=np.asarray(h2.getdata("Yweight"))
    np.testing.assert_allclose(w2[good],w[good],rtol=1e-10,atol=0)
    assert np.all(w2[~good]<=1e-290),"Zero weights changed"
    np.testing.assert_allclose(ph2.data["General"]["Cell"][1:7],ph.data["General"]["Cell"][1:7],rtol=0,atol=1e-4)
    assert len(ph2.data["Atoms"])==len(ph.data["Atoms"])
    assert ph2.data["General"]["SGData"]["SpGrp"].replace(" ","")==ph.data["General"]["SGData"]["SpGrp"].replace(" ","")
    # Compare site coordinates and occupancy, accounting for CIF precision.
    ap,aq=ph.data["General"]["AtomPtrs"],ph2.data["General"]["AtomPtrs"]
    for a,b in zip(ph.data["Atoms"],ph2.data["Atoms"]):
        assert a[ap[1]]==b[aq[1]],(a,b)
        np.testing.assert_allclose(a[ap[0]:ap[0]+4],b[aq[0]:aq[0]+4],rtol=0,atol=1e-4)
    inst2=h2.data["Instrument Parameters"][0]
    for k,v in inst.items():
        if k in inst2 and isinstance(v[1],(int,float,np.number)):
            np.testing.assert_allclose(inst2[k][1],v[1],rtol=1e-6,atol=1e-6,err_msg=k)
    return {"status":"PASS","points":len(x),"range_deg":[x[0],x[-1]],"paper_final_range_deg":RANGES[name],
        "space_group":ph.data["General"]["SGData"]["SpGrp"],"zero_weight_points":int(np.sum(~good)),
        "checks":"angles, observed intensities, weights, unit cell, space group, atom count, site types/coordinates/occupancies, shared numeric instrument parameters"}
def main():
    result={}
    dump(OUT/"provenance.json",{"source":BASE,"git_blob_sha1":FILES,
        "paper":"Ozaki et al. npj Computational Materials (2020), DOI 10.1038/s41524-020-0330-9",
        "original_sources":"AutoFP (Y2O3, DSMO); PowBase (LiCoO2)",
        "notes":"Original licenses apply. Instrument files are author initialization, not independent instrument calibration. Exact weights retained in observed.npz. No refinement."})
    with tempfile.TemporaryDirectory() as t:
        tmp=pathlib.Path(t)
        src=tmp/"source"
        download(src)
        for name in RANGES:
            try:
                result[name]=export(name,src,tmp)
            except Exception as e:
                traceback.print_exc()
                result[name]={"status":"FAIL","error":str(e)}
            print(name,result[name],flush=True)
            dump(OUT/"conversion_report.json",result)
    if any(v["status"]!="PASS" for v in result.values()): raise SystemExit(1)
if __name__=="__main__": main()
