# ui_client_fluent.py
import sys
import socket
import struct
import cv2
import numpy as np
import platform
import threading
from PyQt5.QtWidgets import QApplication, QVBoxLayout, QLabel, QWidget
from PyQt5.QtCore import pyqtSignal, QObject
from PyQt5.QtGui import QIcon
from qfluentwidgets import LineEdit, PushButton, InfoBar, InfoBarPosition


class FrameReceiver(QObject):
    connection_success = pyqtSignal()
    connection_error = pyqtSignal(str)
    disconnected = pyqtSignal()

    def __init__(self, host, port, window_name):
        super().__init__()
        self.host = host
        self.port = port
        self.window_name = window_name
        self.sock = None
        self.running = False

    def recv_exact(self, n):
        data = bytearray()
        while len(data) < n and self.running:
            try:
                chunk = self.sock.recv(n - len(data))
                if not chunk:
                    return None
                data.extend(chunk)
            except socket.error:
                return None
        return bytes(data)

    def start(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5.0)
            self.sock.connect((self.host, self.port))
            self.sock.settimeout(None)
            print(f"[Client] Connected to {self.host}:{self.port}")
        except Exception as e:
            self.connection_error.emit(f"连接失败: {str(e)}")
            return

        self.running = True
        self.connection_success.emit()
        threading.Thread(target=self._recv_loop, daemon=True).start()

    def stop(self):
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
            self.sock = None

    def _recv_loop(self):
        # Create fullscreen window
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.setWindowProperty(self.window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        
        # Hide cursor only on Windows
        if platform.system() == 'Windows':
            try:
                import ctypes
                ctypes.windll.user32.ShowCursor(False)
            except:
                pass
        
        fullscreen = True
        
        try:
            while self.running:
                header = self.recv_exact(8)
                if header is None:
                    print("[Client] Disconnected.")
                    break
                (length,) = struct.unpack(">Q", header)
                payload = self.recv_exact(length)
                if payload is None:
                    print("[Client] Disconnected during frame.")
                    break
                
                arr = np.frombuffer(payload, dtype=np.uint8)
                frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue
                
                cv2.imshow(self.window_name, frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord('q')):  # ESC or 'q'
                    break
                if key == ord('f'):  # Toggle fullscreen
                    fullscreen = not fullscreen
                    cv2.setWindowProperty(
                        self.window_name,
                        cv2.WND_PROP_FULLSCREEN,
                        cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL
                    )
        except Exception as e:
            print(f"[Client] Error: {e}")
        finally:
            # Show cursor only on Windows
            if platform.system() == 'Windows':
                try:
                    import ctypes
                    ctypes.windll.user32.ShowCursor(True)
                except:
                    pass
            cv2.destroyAllWindows()
            if self.sock:
                try:
                    self.sock.close()
                except:
                    pass
            self.disconnected.emit()


class ClientWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Second Screen Client")
        self.resize(360, 200)
        
        # Load icon with error handling
        try:
            self.setWindowIcon(QIcon("./cast.png"))
        except:
            pass

        # Create layout
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Host IP:"))
        self.host_input = LineEdit()
        self.host_input.setText("192.168.50.237")
        layout.addWidget(self.host_input)

        layout.addWidget(QLabel("Port:"))
        self.port_input = LineEdit()
        self.port_input.setText("9999")
        layout.addWidget(self.port_input)

        self.start_btn = PushButton("开始接收")
        layout.addWidget(self.start_btn)

        self.start_btn.clicked.connect(self.start_receiving)

        self.receiver = None

    def start_receiving(self):
        host = self.host_input.text().strip()
        try:
            port = int(self.port_input.text().strip())
        except ValueError:
            InfoBar.error(
                title="输入错误",
                content="端口必须是数字",
                parent=self,
                position=InfoBarPosition.TOP
            )
            return

        if not host:
            InfoBar.error(
                title="输入错误",
                content="请输入主机IP地址",
                parent=self,
                position=InfoBarPosition.TOP
            )
            return

        self.receiver = FrameReceiver(host, port, "SecondScreen")
        self.receiver.connection_success.connect(self.on_connected)
        self.receiver.connection_error.connect(self.show_error)
        self.receiver.disconnected.connect(self.on_disconnected)
        
        InfoBar.info(
            title="连接中",
            content=f"正在连接到 {host}:{port}",
            parent=self,
            position=InfoBarPosition.TOP,
            duration=2000
        )
        
        self.start_btn.setEnabled(False)
        self.receiver.start()

    def on_connected(self):
        InfoBar.success(
            title="已连接",
            content="正在接收画面...",
            parent=self,
            position=InfoBarPosition.TOP,
            duration=2000
        )
        # Hide the control window
        self.hide()

    def on_disconnected(self):
        self.start_btn.setEnabled(True)
        self.show()
        InfoBar.warning(
            title="已断开",
            content="连接已断开",
            parent=self,
            position=InfoBarPosition.TOP,
            duration=2000
        )

    def show_error(self, message):
        InfoBar.error(
            title="错误",
            content=message,
            parent=self,
            position=InfoBarPosition.TOP,
            duration=3000
        )
        self.start_btn.setEnabled(True)

    def closeEvent(self, event):
        """Clean up on window close"""
        if self.receiver:
            self.receiver.stop()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ClientWindow()
    window.show()
    sys.exit(app.exec_())