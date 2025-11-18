# main.py
import sys
import signal
import subprocess
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon
from ui_main import HostMainWindow

def restore_display_mode():
    """恢复到仅电脑屏幕模式 - 作为备用安全机制"""
    try:
        subprocess.run(["DisplaySwitch.exe", "/internal"], check=False)
        print("程序结束，已恢复到仅电脑屏幕模式")
    except Exception as e:
        print(f"恢复显示模式失败: {e}")

def signal_handler(sig, frame):
    """处理系统信号"""
    restore_display_mode()
    sys.exit(0)

if __name__ == "__main__":
    # 注册信号处理函数，处理Ctrl+C等异常终止情况
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        app = QApplication(sys.argv)
        app.setWindowIcon(QIcon("./cast.ico"))
        
        # 确保应用程序退出时恢复显示模式（作为安全机制）
        app.aboutToQuit.connect(restore_display_mode)
        
        window = HostMainWindow()
        window.show()
        
        sys.exit(app.exec_())
    except Exception as e:
        print(f"程序发生异常: {e}")
        restore_display_mode()
        sys.exit(1)