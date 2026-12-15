"""CPU dense stereo pilot. Output is colored points in SfM units, not metric geometry.
Only distinct original panoramas are paired. Reject weak geometry and check depth."""
import argparse,json,math
from pathlib import Path
import cv2,numpy as np,pycolmap
from collections import defaultdict

def pose(im):
    tr=im.cam_from_world()
    return np.asarray(tr.rotation.matrix()),np.asarray(tr.translation)
def xyz(rec,im):
    return {int(p.point3D_id) for p in im.points2D if p.has_point3D()}
def ply(path,points,colors):
    v=np.empty(len(points),dtype=[('x','<f4'),('y','<f4'),('z','<f4'),('red','u1'),('green','u1'),('blue','u1')])
    for i,n in enumerate(('x','y','z')):v[n]=points[:,i]
    for i,n in enumerate(('red','green','blue')):v[n]=colors[:,i]
    with path.open('wb') as f:
        f.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n'%len(v)).encode())
        v.tofile(f)

def main():
    p=argparse.ArgumentParser();p.add_argument('sfm',type=Path);p.add_argument('--max-pairs',type=int,default=18);a=p.parse_args()
    models=[pycolmap.Reconstruction(str(d)) for d in (a.sfm/'sparse').iterdir() if d.is_dir() and (d/'images.bin').exists()]
    if not models:raise RuntimeError('No sparse model')
    rec=max(models,key=lambda m:m.num_reg_images())
    ims=[rec.images[i] for i in rec.reg_image_ids()]
    poses={i.image_id:pose(i) for i in ims}
    centers={i.image_id:-poses[i.image_id][0].T@poses[i.image_id][1] for i in ims}
    ids={i.image_id:xyz(rec,i) for i in ims}
    cameras={}
    for i in ims:
        c=rec.cameras[i.camera_id];f=np.asarray(c.params)
        cameras[i.image_id]=(np.array([[f[0],0,f[2]],[0,f[1],f[3]],[0,0,1.]]),int(c.width),int(c.height))
    # Diagnose whether different virtual views agree on the camera center.
    groups=defaultdict(list)
    for i in ims:groups[i.name.split('_yaw')[0]].append(centers[i.image_id])
    medcent=np.array([np.median(v,axis=0) for v in groups.values()])
    d=np.linalg.norm(medcent[:,None]-medcent[None,:],axis=-1);d[d<1e-8]=np.inf
    unit=float(np.median(np.min(d,axis=1)))
    if not np.isfinite(unit) or unit<=0:raise RuntimeError('No reliable distinct camera centers')
    drift=[float(np.max(np.linalg.norm(v-np.median(v,axis=0),axis=1))/unit) for v in map(np.array,groups.values())]
    candidates=[]
    for idx,i in enumerate(ims):
        R,t=poses[i.image_id];C=centers[i.image_id]
        for j in ims[idx+1:]:
            if i.name.split('_yaw')[0]==j.name.split('_yaw')[0]:continue
            common=ids[i.image_id]&ids[j.image_id]
            if len(common)<25:continue
            R2,t2=poses[j.image_id];C2=centers[j.image_id]
            base=np.linalg.norm(C-C2)
            if base<unit*.35:continue
            if np.dot(R[2],R2[2])<.75:continue
            if abs(np.dot((C2-C)/base,R[2]))>.85:continue
            pts=np.array([rec.points3D[k].xyz for k in common])
            v=pts-C;w=pts-C2;cs=np.sum(v*w,axis=1)/(np.linalg.norm(v,axis=1)*np.linalg.norm(w,axis=1)+1e-12)
            angle=float(np.degrees(np.arccos(np.clip(np.median(cs),-1,1))))
            if not 2.5<=angle<=25:continue
            candidates.append((len(common)*min(angle,12),i,j,pts,angle))
    candidates.sort(key=lambda v:v[0],reverse=True)
    output=[];colors=[];reports=[];usage=defaultdict(int)
    for score,i,j,pts,angle in candidates:
        if len(reports)>=a.max_pairs:break
        if usage[i.image_id]>=2 or usage[j.image_id]>=2:continue
        R,t=poses[i.image_id];R2,t2=poses[j.image_id];K,w,h=cameras[i.image_id];K2,_,_=cameras[j.image_id]
        RR=R2@R.T;TT=t2-RR@t
        try:r1,r2,p1,p2,Q,_,_=cv2.stereoRectify(K,None,K2,None,(w,h),np.ascontiguousarray(RR,dtype=np.float64),np.ascontiguousarray(TT.reshape(3,1),dtype=np.float64),alpha=0,flags=cv2.CALIB_ZERO_DISPARITY)
        except cv2.error:continue
        if abs(p2[0,3])<abs(p2[1,3]):continue
        if not np.all(np.isfinite(Q)):continue
        a1=cv2.imread(str(a.sfm/'perspective'/i.name));a2=cv2.imread(str(a.sfm/'perspective'/j.name))
        if a1 is None or a2 is None:continue
        mx,my=cv2.initUndistortRectifyMap(K,None,r1,p1,(w,h),cv2.CV_32FC1)
        nx,ny=cv2.initUndistortRectifyMap(K2,None,r2,p2,(w,h),cv2.CV_32FC1)
        l=cv2.remap(a1,mx,my,cv2.INTER_LINEAR);r=cv2.remap(a2,nx,ny,cv2.INTER_LINEAR)
        gl=cv2.cvtColor(l,cv2.COLOR_BGR2GRAY);gr=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY)
        # Derive disparity interval from co-visible actual sparse points.
        z=(r1@(R@pts.T+t[:,None]))[2];z=z[z>0]
        if len(z)<20:continue
        sd=-p2[0,3]/z
        low=int(math.floor(np.percentile(sd,3)))-12;high=int(math.ceil(np.percentile(sd,97)))+12
        low=max(-w//2,low);high=min(w//2,high)
        nd=int(math.ceil((high-low)/16))*16
        if nd<16 or nd>256:continue
        def matcher(m):return cv2.StereoSGBM_create(minDisparity=m,numDisparities=nd,blockSize=5,P1=200,P2=800,disp12MaxDiff=1,uniquenessRatio=12,speckleWindowSize=80,speckleRange=2,mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
        dl=matcher(low).compute(gl,gr).astype(np.float32)/16
        rlow=-low-nd+1
        dr=matcher(rlow).compute(gr,gl).astype(np.float32)/16
        yy,xx=np.indices(dl.shape);xr=np.rint(xx-dl).astype(int)
        valid=(dl>low)&(xr>=0)&(xr<w)&(np.abs(dl)>1)
        xclip=np.clip(xr,0,w-1)
        valid&=(dr[yy,xclip]>rlow)&(np.abs(dl+dr[yy,xclip])<1.2)
        valid&=(np.abs(gl.astype(float)-gr[yy,xclip].astype(float))<28)
        valid&=(mx>=1)&(mx<w-2)&(my>=1)&(my<h-2)&(nx[yy,xclip]>=1)&(nx[yy,xclip]<w-2)&(ny[yy,xclip]>=1)&(ny[yy,xclip]<h-2)
        xyzr=cv2.reprojectImageTo3D(dl,Q)
        valid&=np.isfinite(xyzr).all(axis=2)&(xyzr[:,:,2]>np.percentile(z,2)*.65)&(xyzr[:,:,2]<np.percentile(z,98)*1.35)
        # Check the accepted surface against the sparse points independently at projected pixels.
        rp=(r1@(R@pts.T+t[:,None])).T
        pp=(p1[:,:3]@rp.T).T;uv=np.rint(pp[:,:2]/np.maximum(pp[:,2:],1e-9)).astype(int)
        inside=(rp[:,2]>0)&(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)
        uv=uv[inside];zz=rp[inside,2];vv=valid[uv[:,1],uv[:,0]]
        err=np.abs(xyzr[uv[vv,1],uv[vv,0],2]-zz[vv])/zz[vv]
        if len(err)<5 or float(np.median(err))>.18:continue
        xyzv=xyzr[valid];rgb=l[valid][:,::-1]
        if len(xyzv)<1000:continue
        world=(R.T@(r1.T@xyzv.T-t[:,None])).T
        output.append(world);colors.append(rgb);usage[i.image_id]+=1;usage[j.image_id]+=1
        reports.append({'pair':[i.name,j.name],'triangulation_angle_deg':angle,'accepted_pixels':len(world),'sparse_depth_checks':len(err),'median_relative_depth_error':float(np.median(err))})
    report={'stage':'dense_stereo_pilot','registered_views':len(ims),'source_panoramas':len(groups),'candidate_pairs':len(candidates),'accepted_pairs':len(reports),'same_panorama_center_drift_median_over_spacing':float(np.median(drift)),'same_panorama_center_drift_p90_over_spacing':float(np.percentile(drift,90)),'pairs':reports,'metric_scale':False,'georeferenced':False,'mesh':False}
    if output:
        pts=np.concatenate(output);rgb=np.concatenate(colors);report['accepted_points_before_voxel']=len(pts)
        # Voxel sampling avoids pretending repeated observations are separate geometric detail.
        key=np.floor(pts/(unit*.015)).astype(np.int64);_,idx=np.unique(key,axis=0,return_index=True)
        pts=pts[idx];rgb=rgb[idx];report['voxel_sampled_points']=len(pts)
        ply(a.sfm/'dense_stereo.ply',pts,rgb)
    else:report['accepted_points_before_voxel']=report['voxel_sampled_points']=0
    (a.sfm/'dense-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
    if not output:raise RuntimeError('No stereo pair passed quality gate')

if __name__=='__main__':main()
