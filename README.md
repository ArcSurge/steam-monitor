<div align="center">

<img src="/icons/icon_512x512.png" alt="Steam Monitor" width="128" height="128" />

# 🎮 Steam Monitor

😎 Steam下载完成自动关机工具

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

</div>

## ✨ 简介

Steam 监测器是一个轻量级的 Windows 应用程序，用于监控 Steam 游戏下载进度，并在所有选定的游戏下载完成后自动关闭计算机。它提供了一个直观的图形用户界面，让用户可以轻松选择需要监控的游戏，并设置关机前的延迟时间。

## 🚀 功能特性

- 🔍 自动检测 Steam 正在下载的游戏
- 📋 可视化界面展示下载任务列表
- ⏰ 可自定义关机延迟时间（1-999分钟）
- 🎯 支持选择特定游戏进行监控
- 🛑 可随时取消关机计划
- 💤 下载完成后自动关机

## 🖼️ 界面预览

<img src="docs/images/main_ui.png" alt="主界面" width="50%" />

## 💻 系统要求

- Windows 7 或更高版本
- Python 3.8 或更高版本（如需从源码运行）
- Steam 客户端

## 💾 安装方式

### ⬇️ 方法一：使用预编译版本（推荐）

1. 前往 [Releases][releases] 页面下载最新版本
2. 解压下载的文件
3. 运行 `SteamMonitor-vX.X.X.exe`

### 🔧 方法二：从源码运行

1. 克隆或下载此仓库
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 运行程序：
   ```bash
   python steam_monitor_gui.py
   ```

## 📖 使用方法

1. 启动 Steam 客户端并开始下载至少一个游戏
2. 运行 Steam 监测器
3. 在"下载区"区域会自动显示当前正在下载的游戏
4. 将你希望监控的游戏拖拽到"监测区"区域
5. 设置关机延迟时间（默认为 2 分钟）
6. 点击"开始监测"按钮
7. 当所有监控的游戏下载完成后，系统将在指定时间后自动关机
8. 可以随时点击"停止监测"按钮来取消关机计划

## 🏗️ 构建可执行文件

如果你想自己构建可执行文件：

1. 安装 PyInstaller：
   ```bash
   pip install PyInstaller
   ```
2. 运行构建脚本：
   ```bash
   python build.py
   ```
3. 可执行文件将生成在 `dist` 目录中

## 📦 依赖项

- psutil>=5.9.0
- PyQt6>=6.4.0
- watchdog>=2.1.0

## 👨‍💻 开发指南

### 📁 项目结构

```
SteamMonitor/
├── steam_monitor.py        # 核心监控逻辑
├── steam_monitor_gui.py    # 图形界面实现
├── metadata.py             # 项目元数据
├── build.py                # 构建脚本
├── requirements.txt        # 依赖列表
└── icons/                  # 图标资源
```

### ⚙️ 主要组件

1. **MonitorThread**: 后台线程，负责监控Steam进程和下载状态
2. **Steam类**: 封装Steam相关路径和操作
3. **MainWindow**: 主窗口界面及交互逻辑
4. **AutoResizeList**: 自适应高度的列表组件

## ❓ 常见问题

### Q: 程序无法检测到我的下载？

A: 请确认：

- Steam 正在运行
- 有游戏正在下载队列中
- Steam 安装在标准位置

### Q: 关机功能不起作用？

A: 在某些 Windows 版本上，可能需要管理员权限才能执行关机命令。请尝试以管理员身份运行程序。

### Q: 如何卸载？

A: 如果使用的是便携式 exe 版本，直接删除 exe 文件即可。程序不会在系统中留下其他文件。

## 📄 许可证

> Copyright &copy; 2025 [ArcSurge][profile-link].

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解更多详情。

## 🙏 鸣谢

- 感谢 PyQt6、psutil 和 watchdog 等开源项目

<!-- LINK GROUP -->

[profile-link]: https://github.com/ArcSurge
[releases]: https://github.com/ArcSurge/steam-monitor/releases