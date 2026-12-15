# 同济大学嘉定校区 V2.0 建模阶段一

这是连续可移动的 Three.js 三维校园，不是全景浏览器。保留 master 的 V1.2.1；本分支独立开发。

## 数据与建模
- 真实地图 115 个建筑对象、291 条道路路径。15 个建筑对象使用新定制立面/结构，艺嘉楼保留原独立模型。图书馆 12 层 67.3m，东南玻璃幕墙、西北花岗岩和竖窗，依据学校基建资料。
- 德才馆、通达馆、宁远馆等使用实景参考后的不同立面几何；尺寸及窗格数仍近似。致臻楼按竣工和招标文件修正为5层23.95m。朋园6–8号楼已于2026投用，模型使用17层和项目级63.85m设计高度（非逐栋竣工测量），参考规划图红褐色饰面及玻璃窗带。
- 2021 WorldCover 只作粗尺度地表类型证据。2026-10-14、2026-11-10、2026-11-30三期 Sentinel-2 L2A 云筛选植被指数中值栅格共21,120单元，有效覆盖100%。用于连续地表色调及植被位置约束；NDVI 不识别单棵树。Contains modified Copernicus Sentinel data 2026, via Element 84 Earth Search.
- 27张通用 CC0 PBR 贴图及HDRI，屋顶去除重复共面网格、植被按观察距离切换。八个历史数据路口可直接跳转。WASD步行/俯瞰保留。
- 2020 全景不代表2026现状。两个路口的稠密实验获得约110万点，但同一全景虚拟相机中心漂移明显，绝对配准不可靠，未直接融合。

## 主要来源
- 图书馆：https://jjc.tongji.edu.cn/tsjz/jdxq/jdxqtsg.htm
- 风洞研究大楼：https://jjc.tongji.edu.cn/tsjz/jdxq/jdxqfdzxyjdl.htm （OSM风洞中心与该单体对应仍需确认）
- 艺嘉楼：https://www.archiposition.com/items/20250429101939
- 致臻楼：https://xxgk.tongji.edu.cn/index.php?classid=3191&newsid=14570&t=show ; https://czb.tongji.edu.cn/sggl/cgw/zbggNews.jsp?gglx=1&type=B&wid=202006300098495128
- 2026新宿舍：https://jiading.tongji.edu.cn/d5/02/c5497a382210/page.htm ; https://news.xinmin.cn/2023/10/26/32505635.html ; https://czb.tongji.edu.cn/sggl/cgw/zbggNews.jsp?gglx=1&type=B&wid=202404120132738313
- 原始全景：https://doi.org/10.3390/s20226515
- OSM、Overture、ESA WorldCover、Poly Haven；卫星采集日志 https://github.com/han-yu-xiang/cangku/actions/runs/49575126502

## 实际验证
本地真实地图最终基础网格4,197,601三角面、1,043批次；语法、标准几何回归、顶点/UV、建筑高度断言通过。八个路口实际地图碰撞/落脚逻辑检查通过。前两次云端WebGL测试均通过，第三轮（最终含Sentinel数据）记录：https://github.com/han-yu-xiang/cangku/actions/runs/49575822790 。测试标准PBR画面，不等于AO或用户显卡实测，不代表通过真实世界视觉相似度验收。

完整桌面ZIP包含实际地图、遥感、贴图与Three.js依赖；解压后运行run.bat（Node.js 20+）。GitHub分支主要保留源码及可复现数据下载/测试工作流，未提交大体积资源。
