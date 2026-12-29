# Task 3 · RViz 逐帧截图

五次录屏共保存 1,271 张 1600 × 1000 的 PNG。每组都从启动窗口时开始，包含等待仿真加载的画面以及重复帧。压缩包保留原始文件名和原图字节。

| 实验 | 下载 | 图片数 | 主要内容 |
| --- | --- | ---: | --- |
| 第 10 章 | [10.tar.xz](rviz/10.tar.xz) | 304 | 默认视野下的底盘导航 |
| 第 10 章 | [zoom.tar.xz](rviz/zoom.tar.xz) | 303 | 放大路线，笔记选用了 212 和 290 帧 |
| 第 11 章 | [11.tar.xz](rviz/11.tar.xz) | 347 | 默认机位下的右臂抓取 |
| 第 11 章 | [side.tar.xz](rviz/side.tar.xz) | 85 | 侧视角调试，大部分画面静止 |
| 第 11 章 | [rear.tar.xz](rviz/rear.tar.xz) | 232 | 后视角，笔记选用了 140 和 171 帧 |

在仓库根目录可单独解压任意一组。以下示例把放大视图解压到新目录。

```bash
dest=$(mktemp -d)
tar -xJf Task3/archive/rviz/zoom.tar.xz -C "$dest"
ls "$dest/zoom/212.png" "$dest/zoom/290.png"
```

[仿真、RViz 和坐标变换日志](logs/)按录制目录存放。[录制脚本和显示配置](scripts/)沿用实验机的路径和显示编号。运行前请另设输出目录，避免覆盖已有截图。两组独立导航测试的[位姿与控制数据](../data/)保留在原位置。

[实验报告](../REPORT.md) · [学习笔记](../README.md)
