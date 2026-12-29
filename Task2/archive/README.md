# Task 2 · 双雷达建图原始输出

三次独立巡航各自导出一份含 800,000 个点的 ASCII PLY。每个点有 x、y、z 和反射强度四个值。下载时请选择对应行的轨迹。

| 巡航 | 关键帧 | 点云 | 估计轨迹 | 其他输出 |
| --- | ---: | --- | --- | --- |
| 笔记主实验 | 67 | [warehouse.ply](offline/warehouse.ply) | [CSV](offline/warehouse_trajectory.csv) | [参考坐标、栅格和参数](offline/) |
| 离线复跑 | 69 | [warehouse.ply](recheck/warehouse.ply) | [CSV](recheck/warehouse_trajectory.csv) | [复跑图和地图文件](recheck/) |
| 课程三维示例 | 66 | [原始 PLY](demo3d/g2_dual_lidar_3d_map.ply) | [CSV](demo3d/g2_dual_lidar_3d_map_trajectory.csv) | [运行日志](logs/map3d.log) |

用 CloudCompare 打开下载的 PLY 即可查看点云。二维地图的 PGM 和 YAML 请保存在同一个目录中。

[视觉与建图日志](logs/)保留了调试过程。第一次执行检测对照时原图还没生成，当时的报错在 [compare.log](logs/compare.log)，成功复跑的输出在 [recheck/compare.log](logs/recheck/compare.log)。[预览图](previews/)和[离线文档生成脚本](scripts/)也一并留存。

[实验报告](../REPORT.md) · [学习笔记](../README.md)
