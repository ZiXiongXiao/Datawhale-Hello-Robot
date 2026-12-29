# Hello-Robot 学习笔记

Datawhale 第 87 期组队学习 · 从零入门机器人开发与具身智能

## [Task 1 · Isaac Sim 中的 G2 控制实验](Task1/README.md)

在 GPUFree 上运行 Isaac Sim 5.0.0，从方块落地实验开始，记录 G2 轮式双臂机器人的底盘速度控制和双臂关节控制。

[![G2 双臂关节控制实验](Task1/images/g2-arms.png)](Task1/README.md)

[阅读完整笔记、实验截图与复现命令](Task1/README.md)

## [Task 2 · G2 的视觉感知与双雷达建图](Task2/README.md)

货架上的纸箱为什么被识别成行李箱？对比 YOLO26s 和 YOLO-World 在同一张图上的检测结果，再看 G2 怎样用双雷达绘制仓库地图。

[![G2 前置相机画面，YOLO-World 框出五个纸箱](Task2/images/world.jpg)](Task2/README.md)

[学习笔记与实验截图](Task2/README.md) · [详细实验报告与复现步骤](Task2/REPORT.md)

## [Task 3 · G2 自主导航与机械臂规划](Task3/README.md)

关掉移动障碍后，底盘为什么还会绕行？把两次导航轨迹放在一起看，再从桌边看看右臂怎样绕开黄色挡块去拿红块。

[![G2 右臂在 RViz 中的原始路径和优化路径](Task3/images/arm.png)](Task3/README.md)

[学习笔记与 RViz 截图](Task3/README.md) · [详细实验报告与复现步骤](Task3/REPORT.md)

## [Task 4 · G2 选目标与 π0.5 抓放](Task4/README.md)

夹爪到了盒子上方，红块却还在桌上。用固定机位和右腕相机回看 G2 第二次伸手，再对照每次执行 10 步和 50 步的轨迹。

[![π0.5 控制 G2 抬起红色方块](Task4/images/view-46.png)](Task4/README.md)

[学习笔记与双视角 GIF](Task4/README.md) · [实验报告与复现步骤](Task4/REPORT.md)

## [Task 5 · 手臂一直在动，红块怎么还在桌上？](Task5/README.md)

从一段失败的示教出发，看看什么时候该让专家接管，为什么同一段动作换到腕部相机里看，方块像是自己动了起来。

[第 15、16 章学习总结](Task5/README.md) · [停滞检测、优势与光流复算](Task5/check.txt)

## 实验存档与离线阅读

下载对应的 HTML 后，用浏览器打开即可阅读图文和动图。原始数据按实验单独存放，可以只取需要的一组。

| 任务 | 离线版 | 实验资料 |
| --- | --- | --- |
| Task 1 | [G2 控制](offline/Task1.html) | [控制实验截图](Task1/images/) |
| Task 2 | [视觉与建图](offline/Task2.html) | [三次巡航的点云、地图和轨迹](Task2/archive/README.md) |
| Task 3 | [底盘与机械臂规划](offline/Task3.html) | [五组 RViz 原图和录制脚本](Task3/archive/README.md) |
| Task 4 | [模型抓放与实验报告](offline/Task4.html) | [三次执行原帧、原始示教和 LeRobot 数据集](Task4/archive/README.md) |
| Task 5 | [经验纠错与未来预测](offline/Task5.html) | [文字总结和独立检查工具](Task5/archive/README.md) |

这些资料可以直接用普通 Git 下载，无需 Git LFS。完整下载后，在仓库根目录运行 `sha256sum -c SHA256SUMS` 即可核对各任务的 `archive` 文件及离线版。实验日志中的设备标识和内存地址已做脱敏。仿真环境、课程资产和模型权重需另行准备，模型信息见 [Task 4 权重清单](Task4/archive/weights.json)。

课程来源为 [Datawhale Hello-Robot](https://github.com/datawhalechina/hello-robot)。
