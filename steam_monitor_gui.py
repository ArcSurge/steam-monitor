import os
import sys

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QListWidget, QSplitter,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QStatusBar, QWidget, QGroupBox, QAbstractItemView,
    QStyle, QListWidgetItem
)
from PyQt6.QtCore import QTimer, Qt, QSize
from PyQt6.QtGui import (
    QIntValidator, QIcon, QGuiApplication
)

from steam_monitor import get_process, MonitorThread, UpdateType
from metadata import DISPLAY_NAME, get_version


class AutoResizeList(QListWidget):
    """根据内容自适应高度的列表"""

    def sizeHint(self):
        # 计算所有项目的总高度
        height = 0
        for i in range(self.count()):
            item = self.item(i)
            rect = self.visualItemRect(item)
            if rect.isValid():
                height += rect.height()

        # 添加一些额外的空间用于边框和间距
        height += 2 * self.frameWidth()

        # 确保最小高度
        if height == 0:
            height = self.fontMetrics().height() + 2 * self.frameWidth()

        # 添加一点额外空间确保内容完整显示
        height += 10

        return QSize(self.width(), height)

    def minimumSizeHint(self):
        """返回列表的最小尺寸"""

        font_height = self.fontMetrics().height()
        return QSize(100, font_height + 10)


class FixedHeightSplitter(QSplitter):
    """固定高度分配的Splitter"""

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.adjust_sizes_by_content()

    def resizeEvent(self, event):
        self.adjust_sizes_by_content()
        super().resizeEvent(event)

    def adjust_sizes_by_content(self):
        """根据第一个面板的内容调整分割器大小"""
        if self.count() < 2:
            return
        # 获取第一个widget(包含top_list)的推荐高度
        top_widget = self.widget(0)
        top_hint = top_widget.sizeHint()
        top_height = top_hint.height()
        bottom_height = self.height() - top_height - self.handleWidth()
        # 确保高度不小于最小值
        top_height = max(50, top_height)  # 至少50像素
        bottom_height = max(50, bottom_height)  # 至少50像素

        self.setSizes([top_height, bottom_height])

    def minimumSizeHint(self):
        """返回分割器的最小尺寸"""
        return QSize(200, 200)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._initialize_application()

    def _initialize_application(self):
        """初始化应用程序"""
        self._steam_process_exists = None
        self._setup_user_interface()
        self._setup_signals()
        self._setup_steam_monitor()

    def _setup_user_interface(self):
        """设置用户界面"""
        self.setWindowTitle(f"{DISPLAY_NAME} v{get_version()}")
        self.resize(350, 400)
        self.setMinimumSize(300, 350)
        self._central_widget = QWidget()
        self.setCentralWidget(self._central_widget)
        self._layout = QVBoxLayout(self._central_widget)
        self.setStyleSheet(self._get_main_style_sheet())

        # 设置窗口居中显示
        self._center_window()

        self._setup_icon()

        # 顶部标题
        self._setup_title()

        # 使用自定义的 FixedHeightSplitter 实现上下分割
        self._setup_splitter()

        # 上下列表区域
        self._setup_list_areas()

        # 按钮区
        self._setup_buttons()

        # 状态栏
        self._setup_status_bar()

    def _center_window(self):
        """将窗口居中显示"""
        qr = self.frameGeometry()
        cp = QGuiApplication.primaryScreen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def _setup_icon(self):
        """设置图标"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        icon_path = os.path.join(script_dir, "icons", "icon.png")
        self.setWindowIcon(QIcon(icon_path))

    def _setup_title(self):
        """设置标题"""
        title = QLabel("Steam自动关机")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(self._get_title_style_sheet())
        self._layout.addWidget(title)

    def _setup_splitter(self):
        """设置分割器"""
        self._splitter = FixedHeightSplitter(Qt.Orientation.Vertical)
        self._splitter.setHandleWidth(5)  # 分割线宽度
        # 设置分割线可拖拽，允许区域根据内容调整
        self._splitter.setCollapsible(0, False)
        self._splitter.setCollapsible(1, False)
        self._layout.addWidget(self._splitter, 1)

    def _setup_list_areas(self):
        """设置列表区域"""
        # 上侧（源区域）
        top_frame = QGroupBox("下载管理")
        top_layout = QVBoxLayout(top_frame)
        self._top_list = AutoResizeList()  # 使用自定义的自适应列表
        # 原生拖放配置
        self._top_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._top_list.setDragEnabled(True)
        self._top_list.setAcceptDrops(True)
        self._top_list.setDropIndicatorShown(True)
        self._top_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._top_list.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        top_layout.addWidget(self._top_list)
        self._splitter.addWidget(top_frame)

        # 下侧（目标区域）
        bottom_frame = QGroupBox("待监测游戏")
        bottom_layout = QVBoxLayout(bottom_frame)
        self._bottom_list = QListWidget()  # 下方面板使用普通列表
        # 原生拖放配置
        self._bottom_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._bottom_list.setDragEnabled(True)
        self._bottom_list.setAcceptDrops(True)
        self._bottom_list.setDropIndicatorShown(True)
        self._bottom_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._bottom_list.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        bottom_layout.addWidget(self._bottom_list)

        self._btm_ph = QLabel("将待监测游戏拖放到这里")
        self._btm_ph.setObjectName("btm_ph")
        self._btm_ph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bottom_layout.addWidget(self._btm_ph)
        self._splitter.addWidget(bottom_frame)

    def _setup_buttons(self):
        """设置按钮区域"""
        btn_layout = QHBoxLayout()
        self._layout.addLayout(btn_layout)
        self._btn_monitor = QPushButton("开始监测")
        self._btn_monitor.setCheckable(True)
        # 使用 Qt 内置的系统图标
        style = self.style()
        play_icon = style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay)
        self._btn_monitor.setIcon(play_icon)
        self._btn_monitor.setIconSize(QSize(20, 20))
        self._btn_monitor.clicked.connect(self._on_monitor_toggle)

        # 设置按钮的默认焦点策略
        self._btn_monitor.setFocusPolicy(Qt.FocusPolicy.TabFocus)

        hbox = QHBoxLayout()
        self._input_minutes = QLineEdit()
        self._input_minutes.setPlaceholderText("0~999, 默认2")
        # self._input_minutes.setMaximumWidth(150)  # 限制输入框最大宽度
        self._input_minutes.setMaxLength(3)  # 限制最大输入长度为3位数字

        # 设置只能输入数字
        self._input_minutes.setValidator(QIntValidator(1, 999, self._input_minutes))

        # 添加标签
        delay_label = QLabel("延迟时间:")
        delay_label.setObjectName("delay")

        minutes_label = QLabel("分钟")
        minutes_label.setObjectName("minutes")

        hbox.addWidget(delay_label)
        hbox.addWidget(self._input_minutes, 1)
        hbox.addWidget(minutes_label)
        hbox.addWidget(self._btn_monitor, 0)
        btn_layout.addLayout(hbox)

    def _setup_status_bar(self):
        """设置状态栏"""
        self._status = QStatusBar()
        # self._status.setStyleSheet(self._get_status_bar_style_sheet())
        self.setStatusBar(self._status)
        self._update_status("准备就绪")

    def _get_main_style_sheet(self):
        """获取主样式表"""
        return """
            QLabel#btm_ph {
                font-size: 13px;
                color: #333;
                background-color: #E5E5E5;
                border-radius: 4px;
                padding: 3px;
                margin: 1px;
            }
            QLabel#delay, QLabel#minutes {
                font-size: 14px;
                padding: 5px;
            }
            QLabel#delay {
                margin-right: -10px;
            }
            QLabel#minutes {
                margin-left: -7px;
            }
            QLineEdit {
                font-size: 14px;
                padding: 5px;
            }
            QPushButton {
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 14px;
                padding: 6px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #ddd;
            }
            QGroupBox {
                border: 1px solid #E5E5E5;/* #3C3C3C */;
                border-radius: 5px;
                margin-top: 1ex;
                padding-top: 3px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #5e5e5e;
            }
            QStatusBar {
                background-color: rgba(200, 200, 200, 100);
                border-top: 1px solid rgba(100, 100, 100, 100);
                color: #4CAF50;
            }
        """

    def _get_title_style_sheet(self):
        """获取标题样式表"""
        return "font-size: 18pt; font-weight: bold;"

    def _setup_signals(self):
        """设置信号连接"""
        # 信号：监听列表变化
        self._setup_list_signals()

        # 初始状态：上侧列表启用拖放
        self._is_monitoring = False

    def _setup_list_signals(self):
        """设置列表信号连接"""
        self._top_list.model().rowsInserted.connect(self._on_list_changed)
        self._top_list.model().rowsRemoved.connect(self._on_list_changed)
        self._bottom_list.model().rowsInserted.connect(self._on_bottom_list_changed)
        self._bottom_list.model().rowsRemoved.connect(self._on_bottom_list_changed)

    def _setup_steam_monitor(self):
        """设置Steam进程监控"""
        # 初始化Steam进程监控
        self._thread = None
        self._steam_process_name = 'steam.exe'
        self._steam_check_timer = QTimer(self)
        self._steam_process_exists = False
        self._steam_check_timer.timeout.connect(self._check_steam_process_status)

        # 开始检查Steam进程
        self._check_steam_process_status()
        self._steam_check_timer.start(5000)  # 每5秒检查一次

    def _check_steam_process_status(self):
        """检查Steam进程状态"""
        steam_process = get_process(self._steam_process_name)

        if steam_process is not None:
            # 发现Steam进程
            if not self._steam_process_exists:
                # 之前没有进程，现在有了
                self._steam_process_exists = True
                self._update_status("Steam进程运行中")
                # 创建并启动监控线程
                if not self._thread:
                    self._create_and_start_thread(steam_process)
        else:
            # 未找到Steam进程
            if self._steam_process_exists:
                # 之前有进程，现在没有了
                self._steam_process_exists = False
                self._update_status("Steam进程已退出")
                # 停止并清理线程
                self._stop_and_cleanup_thread()
            else:
                # 之前没有进程，现在没有
                self._update_status("Steam进程未启动")

    def _create_and_start_thread(self, steam_process):
        """创建并启动监控线程"""
        self._thread = MonitorThread(steam_process)
        self._thread.update_status.connect(self._update_status)
        self._thread.tasks_update.connect(self._update_tasks)
        self._thread.finished.connect(self._on_thread_finished)  # 连接线程结束信号
        self._thread.start()

    def _on_thread_finished(self):
        """当监控线程结束时调用"""
        self._update_status("监控线程已结束")

        # 线程结束后重置按钮状态
        if self._btn_monitor.isChecked():
            self._btn_monitor.setChecked(False)
            self._stop_monitoring_process()

    def _stop_and_cleanup_thread(self):
        """停止并清理监控线程"""
        if self._thread and self._thread.isRunning():
            self._thread.stop()
            if self._thread.isRunning():
                self._thread.terminate()
                self._thread.wait(1000)
            self._thread = None

    def _on_list_changed(self):
        """当top_list内容发生变化时调用"""
        # 更新列表的几何形状
        self._top_list.updateGeometry()

        # 强制更新父级容器布局
        if self._top_list.parent():
            self._top_list.parent().layout().update()

        # 更新整个窗口布局
        self._layout.update()

        # 通知splitter根据内容调整大小
        self._splitter.adjust_sizes_by_content()

    def _on_bottom_list_changed(self):
        """当bottom_list内容发生变化时调用"""
        self._update_bottom_placeholder()

    def _update_bottom_placeholder(self):
        """更新占位符的显示状态"""
        self._btm_ph.setVisible(self._bottom_list.count() < 1)

    def _on_monitor_toggle(self):
        """切换监测状态：开始监测 / 停止监测"""
        if self._btn_monitor.isChecked():
            self._start_monitoring_process()
        else:
            self._stop_monitoring_process()

    def _start_monitoring_process(self):
        """开始监控进程"""
        if self._bottom_list.count() < 1:
            self._update_status("请选择要监控的项")
            self._btn_monitor.setChecked(False)
            return
        self._is_monitoring = True
        self._btn_monitor.setText("停止监测")
        self._btn_monitor.setStyleSheet(self._get_monitor_button_active_style_sheet())
        # 使用原生停止图标
        style = self.style()
        stop_icon = style.standardIcon(QStyle.StandardPixmap.SP_MediaStop)
        self._btn_monitor.setIcon(stop_icon)
        self._btn_monitor.setIconSize(QSize(20, 20))

        # 禁用上侧列表的拖放和编辑
        self._disable_list_interactions()

    def _get_monitor_button_active_style_sheet(self):
        """获取监控按钮激活状态样式表"""
        return """
            QPushButton {
                background-color: #FFB0B0;
                border-color: #FF4C4C;
            }
            QPushButton:hover {
                background-color: #FF4C4C;
            }
        """

    def _disable_list_interactions(self):
        """禁用列表交互功能"""
        self._top_list.clearSelection()
        self._top_list.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
        self._bottom_list.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
        self._bottom_list.clearSelection()
        self._top_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._bottom_list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._input_minutes.setDisabled(True)
        self._update_status("监测中...")

    def _enable_list_interactions(self):
        """启用列表交互功能"""
        self._top_list.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self._bottom_list.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self._top_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._bottom_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._input_minutes.setEnabled(True)

        # 设置列表的焦点策略
        self._top_list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._bottom_list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _stop_monitoring_process(self):
        """停止监控进程"""
        self._is_monitoring = False
        self._btn_monitor.setText("开始监测")
        self._btn_monitor.setStyleSheet("")
        # 使用原生播放图标
        style = self.style()
        play_icon = style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay)
        self._btn_monitor.setIcon(play_icon)
        self._btn_monitor.setIconSize(QSize(20, 20))

        # 恢复上侧列表的拖放和编辑
        self._enable_list_interactions()
        if self._thread:
            self._thread.cancel_shutdown()
        self._update_status("监测已停止")

    def _check_and_schedule_shutdown(self):
        """检查任务状态并在必要时安排关机"""
        if not self._is_monitoring:
            return

        if self._bottom_list.count() < 1:
            minutes = self._validate_input_minutes()
            self._thread.shutdown(minutes)

    def _are_tasks_in_monitoring_list(self, tasks: list) -> bool:
        """检查给定的任务是否在待监测列表中"""
        all_indices = []
        for task in tasks:
            indices = self._find_item_indices(self._bottom_list, task)
            all_indices.extend(indices)
        # 不在待监测中
        return len(all_indices) >= 1

    def _validate_input_minutes(self):
        """验证输入的分钟数"""
        minutes_text = self._input_minutes.text()
        try:
            minutes = int(minutes_text)
            if minutes <= 0:
                raise ValueError("分钟数必须大于0")
            return minutes
        except ValueError:
            # 默认值为2分钟
            return 2

    def _update_tasks(self, task_type: UpdateType, datas):
        """更新任务列表"""
        if task_type == UpdateType.ADD:
            self._add_items(self._top_list, datas)
        elif task_type == UpdateType.DELETE:
            self._remove_items(self._top_list, datas)
            if self._are_tasks_in_monitoring_list(datas):
                self._remove_items(self._bottom_list, datas)
                self._check_and_schedule_shutdown()

    def _add_items(self, list_widget: QListWidget, task_ids: list[str]):
        """添加项目到列表"""
        for t in task_ids:
            self._add_item(list_widget, t)

    def _add_item(self, list_widget: QListWidget, task_id: str):
        """添加单个项目到列表"""
        app_name = "未知"
        if self._thread is not None:
            app_name = self._thread.get_app_name(task_id)
        item = QListWidgetItem(app_name)
        item.setData(Qt.ItemDataRole.UserRole, str(task_id))
        # 设置项目不可编辑
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        list_widget.addItem(item)

    def _remove_items(self, list_widget: QListWidget, task_ids: list[str]):
        """从列表中移除项目"""
        for t in task_ids:
            index_item = self._find_item_indices(list_widget, t)
            # 从后向前删除避免索引变化
            for index in sorted(index_item, reverse=True):
                self._remove_item(list_widget, index)

    def _remove_item(self, list_widget: QListWidget, index: int):
        """移除列表中的单个项目"""
        item = list_widget.takeItem(index)
        list_widget.removeItemWidget(item)

    def _find_item_indices(self, list_widget: QListWidget, task_id: str):
        """根据任务ID查找项目在列表中的索引位置"""
        model = list_widget.model()
        # 创建起始索引（第一行第一列）
        start_index = model.index(0, 0)

        # 使用模型匹配功能查找匹配项
        matches = model.match(start_index, Qt.ItemDataRole.UserRole, task_id, -1, Qt.MatchFlag.MatchExactly)
        return [m.row() for m in matches]

    def _update_status(self, msg):
        """更新状态信息"""
        self._status.showMessage(msg)

    def closeEvent(self, event):
        """窗口关闭事件"""
        if self._thread and self._thread.isRunning():
            self._thread.stop()

        if self._steam_check_timer and self._steam_check_timer.isActive():
            self._steam_check_timer.stop()

        # 确保定时器被正确删除
        if self._steam_check_timer:
            self._steam_check_timer.deleteLater()

        event.accept()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
