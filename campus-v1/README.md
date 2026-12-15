# 同济大学嘉定校区 V1.0 — 桌面写实渲染工程

原有 `../tongji_jiading.html`（V0.7.1）未修改，仍可直接运行。本目录是独立工程，不是已完成的全校实景复刻。

## 启动（Windows）

1. 安装 Node.js 20 或更新版本（https://nodejs.org/）。可选安装 Python 3.10+，用于 Overture 补充建筑属性。
2. 下载仓库 ZIP、解压，打开本目录，双击 `setup.bat`。它安装 Three.js、尝试下载 OSM、CC0 材质与 HDRI；若有 Python 则尝试下载 Overture 建筑资料并融合，最后打开本地页面。
3. 后续直接双击 `run.bat`，或在该目录运行 `npm start` 后打开 http://127.0.0.1:8765/ 。请不要直接双击 index.html（模块和 Worker 需要 HTTP）。
4. 下载失败不阻止启动；在页面可加载 OSM 或导入旧版已保存的 JSON/XML。联网数据和材质保存在本机 assets/，不上传。
5. `npm run assets` 可重新下载；`npm run assets -- --map-only` 仅更新地图；`npm run assets -- --materials-only` 仅更新材质。失败详情见 assets/acquisition-report.json。
6. 如需融合：`python -m pip install overturemaps "shapely>=2"` 后 `python fuse_overture.py`。生成 assets/osm-fused.json 与 fusion-report.json；启动时优先加载融合文件。地图更新后重新融合，以免读取旧融合结果。

## 控制

鸟瞰拖动与滚轮；步行模式点击场景锁定鼠标，WASD、Shift 快跑、Esc 释放鼠标；选择楼名后前往。地图导入失败时保留已生成的显示模型。高/标准细节切换在 Worker 中重建。真实位置受 OSM 数据覆盖限制。

## 工程结构

- geometry-worker.js：沿用 V0.7.1 几何算法（含建筑中庭、分部、道路、碰撞资料），改为独立 Worker 生成带 UV、压缩法线/颜色的材质批次；每批完整三角形，可独立剔除。无 Three.js 依赖。
- main.mjs：Three.js WebGLRenderer、MeshStandardMaterial、阴影、环境映射、GLTFLoader、鸟瞰/步行、小地图；未找到外部纹理时使用顶点色。实际渲染需本机 WebGL 2。
- acquire.mjs：公开接口下载，校验长度/可用 MD5，记录 SHA-256、来源 URL；不下载任何未授权商业地图影像。
- fuse_overture.py：仅在轮廓 IoU >= 0.72、匹配分数领先 >= 0.08 时填补缺失高度/层数；不改 OSM 原轮廓、不覆盖已存在属性。无覆盖时不会虚构数据。
- reconstruct.py：COLMAP 稀疏摄影测量试验入口。仅在获得授权且有重叠的透视照片后运行，不直接把未校准全景图视为透视相机。稀疏图像注册率 65% 为初筛而非准确率；仍需地理配准、稠密重建和可视化验收。
- test.mjs：几何生成、批次完整性、OSM 导入、道路裁剪、中庭与异常输入回归测试。运行 npm test。

## 独立 GLB 资产

可在 assets/manifest.json 的 models 数组追加 { "url": "./assets/models/example.glb", "position": [x, y, z], "rotation": 0, "scale": 1 }。坐标采用原点 31.28861 N、121.20749 E，X 向东、Z 向南，单位米。此接口仅加载已经有合法来源、坐标已配准的模型；目前无实际校园 GLB 资产。添加模型不会自动删除原程序化建筑，也不会自动更新碰撞。

## 来源与约束

- OSM: https://www.openstreetmap.org/copyright (ODbL)，Overpass 公共接口有频率限制。
- Overture: https://docs.overturemaps.org/getting-data/overturemaps-py/ ，原始属性及来源信息保留。使用或发布派生数据库时遵守相应许可证。
- Poly Haven: https://polyhaven.com/our-api ，CC0 资产，使用 API 显示 Powered by Poly Haven。材质采用通用实拍纹理，不是校园现场原材质。
- 图书馆官方设计资料 https://jjc.tongji.edu.cn/tsjz/jdxq/jdxqtsg.htm 与艺嘉楼 https://www.archiposition.com/items/20250429101939 是现有近似地标模型的设计参考。
- Campus Intersection: https://github.com/tjiiv-cprg/Road-Intersection-Re-ID ，2020 年 3340 张全景，8 个交叉口；公开下载不等于允许游戏再分发，未确认再利用许可，未打包。无实际文件时不执行摄影测量。
- 现成数字孪生、倾斜摄影、激光扫描数据未发现可确认的公开可复用原始下载。禁止把推测的细节称为扫描成果。

## 验证状态（本次开发）

- 高细节内置场景：2,196,045 三角面；139 个网格批次（完整三角形）。
- 标准内置场景及模拟 OSM 场景几何回归测试已执行；真实用户地图、实际 GPU 渲染尚未测试。
- 当前开发环境对 npm、Poly Haven、OSM 域名解析失败，未实际下载任何贴图、HDRI、完整 OSM、Overture 地图或校园影像，故无法声称实景三维重建完成。
- 全校照片级实景、真实独立地标 GLB、3DGS、外部道路影像空间配准仍未完成。先运行 setup.bat 并查看下载和融合报告，再根据实际可用数据验证。
