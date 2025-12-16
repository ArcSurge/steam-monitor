import os
import psutil
import re
import sys
from enum import Enum

# 只导入实际使用的PyQt6模块
from PyQt6.QtCore import QThread, pyqtSignal, QTimer

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class UpdateType(Enum):
    ADD = 0
    DELETE = 1


class MonitorThread(QThread):
    update_status = pyqtSignal(str)
    tasks_update = pyqtSignal(UpdateType, list)

    def __init__(self, steam_proc):
        super().__init__()
        self._steam_proc = steam_proc
        self._current_downloading_tasks = []
        self._app_map = {}
        self._steam = None
        self._countdown_timer = None
        self._countdown_seconds = None
        self._observers = []

    def _initialize_download_monitoring(self, steam: Steam, callback=None):
        """启动下载监控"""
        if not os.path.exists(steam.downloading_path):
            return None

        # 初始化时扫描现有的下载目录
        try:
            self._app_map = {}
            self._current_downloading_tasks = []
            for item in os.listdir(steam.downloading_path):
                item_path = os.path.join(steam.downloading_path, item)
                if os.path.isdir(item_path) and item.isdigit():
                    self._current_downloading_tasks.append(item)
            if len(self._current_downloading_tasks) < 1:
                self.update_status.emit("暂未找到正在下载的游戏")
            else:
                self._app_map = self._build_name_map(self._current_downloading_tasks)
                self.tasks_update.emit(UpdateType.ADD, self._current_downloading_tasks)
                self.update_status.emit(f"发现 {len(self._current_downloading_tasks)} 个正在进行的下载任务")
        except Exception as e:
            print(f"扫描初始下载目录时出错: {e}")

        event_handler = SteamDownloadingFileMonitor(callback, steam)
        observer = Observer()
        observer.schedule(event_handler, steam.downloading_path, recursive=False)
        observer.start()
        return observer

    def _handle_download_change(self, change_type, dir_name):
        """处理下载状态变化"""
        if change_type == 'download_started':
            print(f"开始下载: {dir_name}")
            if dir_name not in self._current_downloading_tasks:
                self._current_downloading_tasks.append(dir_name)
                self._app_map.update(self._build_name_map([dir_name]))
                self.update_status.emit(f"开始下载: {self.get_app_name(dir_name)}")
                self.tasks_update.emit(UpdateType.ADD, [dir_name])
        elif change_type == 'download_finished':
            print(f"下载完成或取消: {dir_name}")
            if dir_name in self._current_downloading_tasks:
                self.update_status.emit(f"下载完成: {self.get_app_name(dir_name)}")
                self._current_downloading_tasks.remove(dir_name)
                self._app_map.pop(dir_name, None)
                self.tasks_update.emit(UpdateType.DELETE, [dir_name])

    def run(self):
        self.update_status.emit("欢迎")
        self._steam = Steam(self._steam_proc)
        if not self._steam.install_path:
            print("未找到 Steam 安装路径")
            sys.exit(1)
        print(f"Steam 安装路径：{self._steam.install_path}")

        self._observers = []

        # 监控downloading目录下的文件夹变化
        downloading_observer = self._initialize_download_monitoring(self._steam, self._handle_download_change)
        if downloading_observer:
            self._observers.append(downloading_observer)

        # 运行事件循环以保持线程活跃
        self.exec()

    def _build_name_map(self, task_list: list):
        """构建游戏名称映射表"""
        app_map = {}
        if not task_list:
            return app_map

        print("正在构建游戏库索引...")
        for task in task_list:
            file_path = os.path.join(self._steam.library_path, f"appmanifest_{task}.acf")
            if not os.path.exists(file_path):
                continue
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                appid_match = re.search(r'"appid"\s+"(\d+)"', content)
                name_match = re.search(r'"name"\s+"([^"]+)"', content)
                if appid_match and name_match:
                    app_map[appid_match.group(1)] = name_match.group(1)
            except Exception as e:
                print(f"解析文件 {file_path} 时出错: {e}")
                continue
        print(f"索引构建完成，共找到 {len(app_map)} 个游戏。\n")
        return app_map

    def get_app_name(self, task_id):
        """获取应用名称"""
        return self._app_map.get(task_id, "未知")

    def cancel_shutdown(self):
        """取消关机计划"""
        # 停止倒计时器（如果正在运行）
        if self._countdown_timer:
            self._countdown_timer.stop()
            self._countdown_timer.deleteLater()
            self._countdown_timer = None

        self.update_status.emit("关机计划已取消")

    def shutdown(self, minutes):
        """执行关机操作"""
        self.update_status.emit(f"将在 {minutes} 分钟后关机")
        self._countdown_seconds = minutes * 60
        self._countdown_timer = QTimer()
        self._countdown_timer.timeout.connect(self._update_countdown_display)
        self._countdown_timer.start(1000)

    def _update_countdown_display(self):
        """更新倒计时显示"""
        if self._countdown_seconds > 0:
            minutes = self._countdown_seconds // 60
            seconds = self._countdown_seconds % 60
            self.update_status.emit(f"关机倒计时: {minutes:02d}:{seconds:02d}")
            self._countdown_seconds -= 1
        else:
            self._execute_shutdown()

    def _execute_shutdown(self):
        """执行关机操作"""
        self.update_status.emit("正在关机...")
        self._countdown_timer.stop()
        # 倒计时结束后执行关机命令
        try:
            os.system("shutdown /s /t 0")
        except Exception as e:
            self.update_status.emit(f"执行关机命令失败: {str(e)}")
        self._countdown_timer.deleteLater()

    def stop(self):
        """停止线程"""
        # 停止观察者
        for observer in self._observers:
            observer.stop()
            observer.join()

        # 退出事件循环
        self.quit()
        self.wait()

class SteamDownloadingFileMonitor(FileSystemEventHandler):

    def __init__(self, callback=None, steam: Steam = None):
        self.callback = callback
        self.steam = steam

    def on_created(self, event):
        # 只监控 downloading 目录下的第一层数字目录
        if not event.is_directory and not os.path.isdir(event.src_path):
            return

        # 检查是否为 downloading 目录下的直接子目录且目录名为数字
        if self.steam.is_valid_downloading_dir(event.src_path):
            print(f"检测到新的下载任务: {event.src_path}")
            if self.callback:
                self.callback('download_started', os.path.basename(event.src_path))

    def on_deleted(self, event):
        # 处理删除事件时，即使目录已被删除，我们仍可以通过路径规则来判断

        # 检查是否为 downloading 目录下的直接子目录且目录名为数字
        if self.steam.is_valid_downloading_dir(event.src_path):
            print(f"检测到下载任务完成或取消: {event.src_path}")
            if self.callback:
                self.callback('download_finished', os.path.basename(event.src_path))


class Steam:
    def __init__(self, process):
        self.process_name = 'steam.exe'
        self.process = process
        self.install_path = self._get_main_path()
        self.library_path = self._get_library_folder()
        self.downloading_path = self._get_downloading_path()

    def is_valid_downloading_dir(self, dir_path):
        """
        检查给定路径是否为有效的下载目录
        """
        dir_name = os.path.basename(dir_path)
        parent_dir = os.path.dirname(dir_path)

        return (self.downloading_path and
                os.path.normpath(parent_dir) == os.path.normpath(self.downloading_path) and
                dir_name.isdigit())

    def _get_library_folder(self):
        return os.path.join(self.install_path, "steamapps")

    def _get_downloading_path(self):
        return os.path.join(self.library_path, "downloading")

    def _get_main_path(self):
        exe_path = self.process.exe()
        proc_dir = os.path.dirname(exe_path)
        return proc_dir


def get_process(process_name: str):
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name']:
                proc_name = proc.info['name'].lower()
                if proc_name == process_name:
                    return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None
