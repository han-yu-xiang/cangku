# 同济嘉定实景重建实验版

这是独立实验项目，不替换 `campus-v1` 或稳定的 V1.2.1。目标是使用真实校园影像重建，而非随机增加程序化模型细节。

## Windows 实景浏览

1. 安装 Python 3.10+（加入 PATH）、Node.js 20+、7-Zip（标准安装路径即可）。
2. 双击 `setup.bat`。首次运行将从数据集作者提供的 Google Drive 下载约 561 MiB 的原始 RAR，校验并生成本地照片索引，然后启动浏览器。需要能访问该下载地址、GitHub、PyPI 和 npm。
3. 如果 Google Drive 不可达，可从作者的 [百度网盘镜像](https://pan.baidu.com/s/14rQIfQq_WVhTtx-BE_FfgQ)（提取码 `br05`）下载原始 RAR，放入 `data/intersection_search_dwx.rar` 后重新运行 `setup.bat`。以后可直接双击 `run.bat`，访问 http://127.0.0.1:8766。
4. 选择原始路口和位置类别、切换采集帧，拖动查看 360° 实拍环境，滚轮调节视野。

真实影像来自 Campus Intersection dataset（Sensors 2020, 20(22), 6515，https://doi.org/10.3390/s20226515）；作者仓库 https://github.com/tjiiv-cprg/Road-Intersection-Re-ID 。原始照片不包含在本项目仓库及分发包中，由本地脚本直接从作者源下载。仅作研究实验，请遵守原数据作者的使用条件。

## 稀疏三维实验

`panorama_sfm.py` 将等距柱状全景图转换为明确内参的透视视图，然后通过 COLMAP 求相对相机位姿和稀疏点云。完成影像准备后也可双击 `reconstruct.bat` 在本机求解，优先试路口 0 或 2；建议 Python 3.12 x64。相关依赖及命令见 `.github/workflows/campus-sfm.yml`。查看脚本的 `--help` 获取参数。浏览器支持导入 PLY 点云（独立局部坐标）。

## 当前边界

- 真实历史照片浏览与连续自由漫游不是一回事；位置类别并非精确 GPS 或完整相机外参。
- 2020 年论文中的校园影像不代表 2026 年的最新校园状态。
- 未验证绝对尺度、地理配准及跨路口连续重建；稀疏 SfM 也不代表可交付的稠密照片级模型。
- 不把估算的楼体、植被或其他设施冒充实测结果。不确认授权的原始照片及其可视化重建产物不上传公共仓库。

## 实际验证

- 原始压缩包 587,308,855 bytes；实际索引 3,348 张图像、8 个路口。
- [浏览器测试](https://github.com/han-yu-xiang/cangku/actions/runs/49540731772)：实际照片加载、旋转、换帧和换路口全部通过，无前端异常。
- [稀疏 SfM 测试](https://github.com/han-yu-xiang/cangku/actions/runs/49540138135)：路口 0 注册 96/96 个视图，4,562 个点；路口 2 注册 87/96 个视图，3,616 个点。重投影误差分别为 0.764 和 0.725 像素。
- 稠密立体匹配是独立的实验，不保证所有场景均能通过质量门槛。
