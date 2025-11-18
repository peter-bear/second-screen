# ui_main.py
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSystemTrayIcon, QMenu, QAction, QApplication
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from qfluentwidgets import (
    LineEdit, PushButton, ComboBox, InfoBar, InfoBarPosition, FluentWindow
)
import subprocess
from qfluentwidgets import FluentIcon as FIF
import threading
from host_core import ScreenHost


class HostWidget(QWidget):
    """主界面内容部分"""
    log_signal = pyqtSignal(str, bool)  # 用于线程安全的日志显示
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.host = None
        self.is_running = False
        
        # 连接信号
        self.log_signal.connect(self._show_message_slot)
        
        # ========== 输入框与控件 ==========
        self.host_edit = LineEdit(self)
        self.host_edit.setText("0.0.0.0")
        self.host_edit.setPlaceholderText("Bind address")

        self.port_edit = LineEdit(self)
        self.port_edit.setText("9999")
        self.port_edit.setPlaceholderText("Port number")

        self.fps_edit = LineEdit(self)
        self.fps_edit.setText("120")
        self.fps_edit.setPlaceholderText("Frames per second")

        self.quality_edit = LineEdit(self)
        self.quality_edit.setText("90")
        self.quality_edit.setPlaceholderText("JPEG quality (1-100)")

        self.width_edit = LineEdit(self)
        self.width_edit.setText("1920")
        self.width_edit.setPlaceholderText("Target width")

        self.height_edit = LineEdit(self)
        self.height_edit.setText("1080")
        self.height_edit.setPlaceholderText("Target height")

        self.monitor_edit = LineEdit(self)
        self.monitor_edit.setText("2")
        self.monitor_edit.setPlaceholderText("Monitor number")

        self.scale_combo = ComboBox(self)
        self.scale_combo.addItems(["none", "lanczos", "cubic", "area"])
        self.scale_combo.setCurrentIndex(0)
        
        self.sharpen_combo = ComboBox(self)
        self.sharpen_combo.addItems(["none", "light", "medium", "strong"])
        self.sharpen_combo.setCurrentIndex(0)

        self.start_btn = PushButton("Start Server", self)
        self.start_btn.setMinimumHeight(35)
        
        self.stop_btn = PushButton("Stop Server", self)
        self.stop_btn.setMinimumHeight(35)
        self.stop_btn.setEnabled(False)

        # ========== 布局 ==========
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)

        def add_row(label_text, widget):
            h = QHBoxLayout()
            h.setSpacing(10)
            label = QLabel(label_text)
            label.setFixedWidth(100)
            label.setStyleSheet("font-size: 13px;")
            h.addWidget(label)
            h.addWidget(widget)
            layout.addLayout(h)

        add_row("Host:", self.host_edit)
        add_row("Port:", self.port_edit)
        add_row("Monitor:", self.monitor_edit)
        add_row("FPS:", self.fps_edit)
        add_row("Quality:", self.quality_edit)
        add_row("Width:", self.width_edit)
        add_row("Height:", self.height_edit)
        add_row("Scale Method:", self.scale_combo)
        add_row("Sharpen:", self.sharpen_combo)

        # 添加一些间距
        layout.addSpacing(10)

        # 按钮布局
        btns = QHBoxLayout()
        btns.setSpacing(15)
        btns.addWidget(self.start_btn)
        btns.addWidget(self.stop_btn)
        layout.addLayout(btns)

        # 底部弹性空间
        layout.addStretch()

        # 绑定事件
        self.start_btn.clicked.connect(self.start_host)
        self.stop_btn.clicked.connect(self.stop_host)

    def _show_message_slot(self, text, success):
        """线程安全的消息显示槽函数"""
        InfoBar.success(
            title='Info' if success else 'Error',
            content=text,
            orient=Qt.Horizontal,
            isClosable=True,
            position=InfoBarPosition.BOTTOM_RIGHT,
            duration=3000,
            parent=self.parent_window or self
        )

    def show_message(self, text, success=True):
        """从任何线程调用的日志回调"""
        self.log_signal.emit(text, success)

    def start_host(self):
        if self.is_running:
            self.show_message("Server is already running!", False)
            return

        try:
            self.set_display_mode("extend")
            
            # 验证输入
            host = self.host_edit.text().strip()
            port = int(self.port_edit.text())
            fps = int(self.fps_edit.text())
            quality = int(self.quality_edit.text())
            width = int(self.width_edit.text())
            height = int(self.height_edit.text())
            monitor = int(self.monitor_edit.text())
            scale = self.scale_combo.currentText()
            sharpen = self.sharpen_combo.currentText()

            # 参数验证
            if not (1 <= port <= 65535):
                raise ValueError("Port must be between 1 and 65535")
            if not (1 <= fps <= 240):
                raise ValueError("FPS must be between 1 and 240")
            if not (1 <= quality <= 100):
                raise ValueError("Quality must be between 1 and 100")
            if not (100 <= width <= 7680):
                raise ValueError("Width must be between 100 and 7680")
            if not (100 <= height <= 4320):
                raise ValueError("Height must be between 100 and 4320")
            if not (1 <= monitor <= 10):
                raise ValueError("Monitor must be between 1 and 10")

            # 创建 Host 实例
            self.host = ScreenHost(
                host=host,
                port=port,
                fps=fps,
                quality=quality,
                width=width,
                height=height,
                scale_method=scale,
                sharpen=sharpen,
                monitor=monitor,
                log_callback=self.show_message
            )

            # 禁用输入控件
            self._set_inputs_enabled(False)
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.is_running = True

            # 在后台线程启动服务器
            threading.Thread(target=self._run_host, daemon=True).start()
            
            self.show_message(f"Starting server on {host}:{port}...")

        except ValueError as e:
            self.show_message(f"Invalid input: {str(e)}", False)
            self.set_display_mode("internal")
        except Exception as e:
            self.show_message(f"Error: {str(e)}", False)
            self.set_display_mode("internal")

    def _run_host(self):
        """在后台线程中运行 host"""
        try:
            self.host.start()
        except Exception as e:
            self.show_message(f"Server error: {str(e)}", False)
            self.is_running = False
            # 使用 QTimer 在主线程恢复 UI 状态
            QTimer.singleShot(0, lambda: self._set_inputs_enabled(True))
            QTimer.singleShot(0, lambda: self.start_btn.setEnabled(True))
            QTimer.singleShot(0, lambda: self.stop_btn.setEnabled(False))

    def stop_host(self):
        if not self.is_running or not self.host:
            self.show_message("Server is not running!", False)
            return

        try:
            self.host.stop()
            self.is_running = False
            self._set_inputs_enabled(True)
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.show_message("Server stopped successfully")
            self.set_display_mode("internal")
        except Exception as e:
            self.show_message(f"Error stopping server: {str(e)}", False)

    def _set_inputs_enabled(self, enabled):
        """启用/禁用所有输入控件"""
        self.host_edit.setEnabled(enabled)
        self.port_edit.setEnabled(enabled)
        self.fps_edit.setEnabled(enabled)
        self.quality_edit.setEnabled(enabled)
        self.width_edit.setEnabled(enabled)
        self.height_edit.setEnabled(enabled)
        self.monitor_edit.setEnabled(enabled)
        self.scale_combo.setEnabled(enabled)
        self.sharpen_combo.setEnabled(enabled)

    def closeEvent(self, event):
        """窗口关闭时停止服务器"""
        if self.is_running and self.host:
            self.host.stop()
        event.accept()

    def set_display_mode(self, mode):
        """设置显示模式"""
        try:
            if mode == "extend":
                subprocess.run(["DisplaySwitch.exe", "/extend"], check=False)
                # 不在UI线程中添加长时间等待
                print("已切换到扩展显示模式")
            elif mode == "internal":
                subprocess.run(["DisplaySwitch.exe", "/internal"], check=False)
                print("已切换到仅电脑屏幕模式")
        except Exception as e:
            print(f"切换显示模式失败: {e}")
            self.show_message(f"切换显示模式失败: {e}", False)

class HostMainWindow(FluentWindow):
    """主界面：基于 Fluent 风格的屏幕推流 Host"""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Screen Stream Host")
        self.resize(520, 550)

        # ===== 主界面 =====
        self.host_widget = HostWidget(self)
        self.host_widget.setObjectName('hostWidget')
        self.addSubInterface(self.host_widget, FIF.HOME, 'home')

        # ===== 托盘图标 =====
        self.tray_icon = QSystemTrayIcon(QIcon("./cast.ico"), self)

        # 托盘菜单
        tray_menu = QMenu()
        show_action = QAction("显示主界面", self)
        quit_action = QAction("退出程序", self)

        show_action.triggered.connect(self.showNormal)
        quit_action.triggered.connect(self.exit_app)

        tray_menu.addAction(show_action)
        tray_menu.addAction(quit_action)
        self.tray_icon.setContextMenu(tray_menu)

        # 双击托盘图标恢复窗口
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()

    def closeEvent(self, event):
        """关闭窗口时最小化到托盘，而不是退出"""
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "后台运行",
            "程序已最小化到托盘，可右键托盘图标退出。",
            QSystemTrayIcon.Information,
            2000
        )

    def exit_app(self):
        """真正退出程序"""
        # 停止推流服务
        if hasattr(self.host_widget, "host") and self.host_widget.host:
            self.host_widget.host.stop()
            
            # 如果正在运行，确保退出时切换回仅电脑屏幕模式
            if hasattr(self.host_widget, "is_running") and self.host_widget.is_running:
                self.host_widget.set_display_mode("internal")
        
        self.tray_icon.hide()
        QApplication.quit()

    def on_tray_activated(self, reason):
        """双击托盘图标恢复窗口"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()
            self.activateWindow()