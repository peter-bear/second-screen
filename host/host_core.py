# host_core.py
import socket, struct, sys, time, threading, queue
import cv2, numpy as np
from PIL import Image

if sys.platform == 'win32':
    import win32gui, win32ui, win32con, win32api


class ScreenHost:
    def __init__(self, host="0.0.0.0", port=9999, quality=90, fps=60,
                 width=1920, height=1080, scale_method='lanczos',
                 sharpen='none', use_png=False, monitor=1, log_callback=None):
        self.args = locals()
        self.args.pop("self")
        self.server = None
        self.conn = None
        self.frame_queue = queue.Queue(maxsize=10)
        self.stop_event = threading.Event()
        self.log = log_callback or print

    def _log(self, text):
        self.log(f"[Host] {text}")

    def create_capture_context(self, bbox):
        left, top, width, height = bbox
        hdesktop = win32gui.GetDesktopWindow()
        desktop_dc = win32gui.GetWindowDC(hdesktop)
        img_dc = win32ui.CreateDCFromHandle(desktop_dc)
        mem_dc = img_dc.CreateCompatibleDC()
        screenshot = win32ui.CreateBitmap()
        screenshot.CreateCompatibleBitmap(img_dc, width, height)
        mem_dc.SelectObject(screenshot)
        return {
            "hdesktop": hdesktop,
            "desktop_dc": desktop_dc,
            "img_dc": img_dc,
            "mem_dc": mem_dc,
            "bitmap": screenshot,
            "bbox": (left, top, width, height)
        }

    def release_capture_context(self, ctx):
        try:
            ctx["mem_dc"].DeleteDC()
            win32gui.DeleteObject(ctx["bitmap"].GetHandle())
            ctx["img_dc"].DeleteDC()
            win32gui.ReleaseDC(ctx["hdesktop"], ctx["desktop_dc"])
        except Exception as e:
            self._log(f"Error releasing context: {e}")

    def screenshot_fast(self, ctx):
        left, top, width, height = ctx["bbox"]
        
        try:
            ctx["mem_dc"].BitBlt((0, 0), (width, height),
                                 ctx["img_dc"], (left, top),
                                 win32con.SRCCOPY)

            # 绘制鼠标
            try:
                cursor_info = win32gui.GetCursorInfo()
                if cursor_info[0]:
                    cursor_handle = cursor_info[1]
                    cursor_pos = cursor_info[2]
                    x, y = cursor_pos[0]-left, cursor_pos[1]-top
                    if 0 <= x < width and 0 <= y < height:
                        win32gui.DrawIconEx(ctx["mem_dc"].GetSafeHdc(), x, y,
                                             cursor_handle, 0, 0, 0, None,
                                             win32con.DI_NORMAL | win32con.DI_DEFAULTSIZE)
            except Exception:
                pass  # 鼠标绘制失败不影响主流程

            # 转 numpy
            bmpinfo = ctx["bitmap"].GetInfo()
            bmpstr = ctx["bitmap"].GetBitmapBits(True)
            img = Image.frombuffer('RGB', (bmpinfo['bmWidth'], bmpinfo['bmHeight']),
                                   bmpstr, 'raw', 'BGRX', 0, 1)
            frame = np.array(img)
            return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        except Exception as e:
            raise RuntimeError(f"Screenshot failed: {e}")

    def downscale(self, frame, target_w, target_h, method):
        if method == 'none':
            return frame
        h, w = frame.shape[:2]
        scale = min(target_w/w, target_h/h)
        new_w, new_h = int(w*scale), int(h*scale)
        interp = {
            'lanczos': cv2.INTER_LANCZOS4,
            'cubic': cv2.INTER_CUBIC,
            'area': cv2.INTER_AREA
        }.get(method, cv2.INTER_AREA)
        return cv2.resize(frame, (new_w, new_h), interpolation=interp)

    def sharpen(self, frame, level):
        if level == 'none': return frame
        kernels = {
            'light': np.array([[0, -0.5, 0], [-0.5, 3, -0.5], [0, -0.5, 0]]),
            'medium': np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]]),
            'strong': np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
        }
        return cv2.filter2D(frame, -1, kernels[level])

    def start(self):
        self.stop_event.clear()
        args = self.args
        
        try:
            self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server.bind((args["host"], args["port"]))
            self.server.listen(1)
            self._log(f"Waiting for client at {args['host']}:{args['port']}...")
            
            self.conn, addr = self.server.accept()
            self._log(f"Client connected: {addr}")
            
            self.conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # 关闭 Nagle 算法，减少延迟
            self.conn.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 2**20)  # 扩大发送缓冲区 (1MB)

            # 选屏幕
            monitors = win32api.EnumDisplayMonitors()
            m_idx = max(0, min(args["monitor"]-1, len(monitors)-1))
            mon = monitors[m_idx][2]
            bbox = (mon[0], mon[1], mon[2]-mon[0], mon[3]-mon[1])
            self._log(f"Capturing monitor {args['monitor']} ({bbox[2]}x{bbox[3]})")

            # 将 bbox 传递给线程
            self.bbox = bbox
            
            # 启动工作线程
            threading.Thread(target=self._capture_loop, daemon=True).start()
            threading.Thread(target=self._send_loop, daemon=True).start()
            
        except Exception as e:
            self._log(f"Failed to start: {e}")
            self.stop()
            raise

    def _capture_loop(self):
        args = self.args
        fps_interval = 1 / args["fps"]
        
        # 在截图线程内创建上下文
        ctx = None
        try:
            ctx = self.create_capture_context(self.bbox)
            self._log("Capture thread started")
            
            while not self.stop_event.is_set():
                try:
                    frame = self.screenshot_fast(ctx)
                    frame = self.downscale(frame, args["width"], args["height"], args["scale_method"])
                    frame = self.sharpen(frame, args["sharpen"])
                    
                    try:
                        self.frame_queue.put(frame, timeout=0.01)
                    except queue.Full:
                        pass
                        
                except Exception as e:
                    self._log(f"Capture error: {e}")
                    time.sleep(0.1)
                    
                time.sleep(fps_interval)
                
        except Exception as e:
            self._log(f"Fatal capture error: {e}")
        finally:
            if ctx:
                self.release_capture_context(ctx)
            self._log("Capture thread stopped")

    def _send_loop(self):
        args = self.args
        # frame_count = 0
        # start_time = time.time()
        
        try:
            self._log("Send thread started")
            while not self.stop_event.is_set():
                try:
                    frame = self.frame_queue.get(timeout=0.01)
                except queue.Empty:
                    continue
                    
                try:
                    ok, buf = cv2.imencode(".png" if args["use_png"] else ".jpg",
                                           frame, [cv2.IMWRITE_JPEG_QUALITY, args["quality"]])
                                        
                    if not ok:
                        continue
                        
                    data = buf.tobytes()
                    header = struct.pack(">Q", len(data))
                    
                    self.conn.sendall(header)
                    self.conn.sendall(data)
                    
                    # frame_count += 1

                    # # 每 100 帧统计一次
                    # if frame_count % 100 == 0:
                    #     elapsed = time.time() - start_time
                    #     fps = 100 / elapsed  # 最近 100 帧的 FPS
                    #     self._log(f"FPS: {fps:.2f}")
                    #     start_time = time.time()  # 重置计时器
                    #     frame_count = 0
                        
                except (BrokenPipeError, ConnectionResetError, OSError) as e:
                    self._log(f"Connection lost: {e}")
                    self.stop_event.set()
                    break
                except Exception as e:
                    self._log(f"Send error: {e}")
                    
        finally:
            self._log("Send thread stopped")

    def stop(self):
        self._log("Stopping...")
        self.stop_event.set()
        
        try:
            if self.conn:
                self.conn.close()
        except Exception:
            pass
            
        try:
            if self.server:
                self.server.close()
        except Exception:
            pass
            
        self._log("Host stopped")