# Screen Stream - 笔记本作为台式机副屏

一个高性能的屏幕串流解决方案，可以将你的笔记本电脑变成台式机的无线副屏，通过WiFi实现30-40 FPS的流畅传输。

## 📋 目录
- [概述](#概述)
- [功能特点](#功能特点)
- [系统要求](#系统要求)
- [安装步骤](#安装步骤)
- [使用方法](#使用方法)
- [自行编译](#自行编译)
- [配置说明](#配置说明)
- [常见问题](#常见问题)

## 🎯 概述

本应用程序可以让你将笔记本电脑用作台式电脑的无线副屏。它包含两个组件：
- **Host（台式机端）**: 捕获并推流屏幕
- **Client（笔记本端）**: 接收并显示画面

## ⚠️ 重要提示

**本软件仅适用于 Windows 系统**
- Host（台式机端）：仅支持 Windows 10/11
- Client（笔记本端）：仅支持 Windows 10/11
- 需要在防火墙中开放端口（详见下方说明）

## ✨ 功能特点

- **高性能**: 通过WiFi实现30-40 FPS的流畅传输
- **灵活配置**: 可调节分辨率、质量和帧率
- **多种缩放方法**: Lanczos、Cubic、Area 或不缩放
- **图像增强**: 可选的锐化效果（轻度、中度、强度）
- **多显示器支持**: 选择要推流的显示器
- **系统托盘集成**: 最小化到托盘后台运行
- **自动显示切换**: 推流开始时自动扩展显示

## 📦 系统要求

### 台式机（Host）要求
1. **Windows 10/11 操作系统**
2. **虚拟显示驱动程序** - 首次使用前必须安装
   - 下载并安装：https://github.com/VirtualDrivers/Virtual-Display-Driver
   - 按照 VirtualDisplayDriverController 文件夹中的说明进行安装
3. **Python 3.8+**（仅在从源码编译时需要）

### 笔记本（Client）要求
1. **Windows 10/11 操作系统**
2. **Python 3.8+**（仅在从源码编译时需要）
3. **与台式机处于同一WiFi网络**

## 🔥 Windows 防火墙端口开放

### 最简单的方法：使用命令行开放端口

1. **以管理员身份运行命令提示符**
   - 按 `Win + S` 搜索 "cmd"
   - 右键点击"命令提示符"
   - 选择"以管理员身份运行"

2. **执行以下命令**（开放9999端口）：
   ```cmd
   netsh advfirewall firewall add rule name="ScreenStream-TCP" dir=in action=allow protocol=TCP localport=9999
   netsh advfirewall firewall add rule name="ScreenStream-UDP" dir=in action=allow protocol=UDP localport=9999
   ```

3. **验证规则已添加**：
   ```cmd
   netsh advfirewall firewall show rule name="ScreenStream-TCP"
   ```

### 如果需要删除规则：
```cmd
netsh advfirewall firewall delete rule name="ScreenStream-TCP"
netsh advfirewall firewall delete rule name="ScreenStream-UDP"
```

### 备选方法：图形界面方式

1. 按 `Win + R`，输入 `wf.msc`，回车
2. 点击左侧"入站规则"
3. 点击右侧"新建规则"
4. 选择"端口" → 下一步
5. 选择"TCP"，输入端口号 `9999` → 下一步
6. 选择"允许连接" → 下一步
7. 全选（域、专用、公用）→ 下一步
8. 输入名称 "ScreenStream" → 完成

## 🚀 安装步骤

### 方式一：使用预编译程序（推荐）

#### 台式机（Host）设置：
1. 首先安装虚拟显示驱动（见上方链接）
2. 进入 `host/dist/` 文件夹
3. 确保 `main.exe` 和 `cast.ico` 在同一目录
4. 运行 `main.exe`

#### 笔记本（Client）设置：
1. 进入 `client/dist/` 文件夹
2. 确保 `main.exe` 和 `cast.png` 在同一目录
3. 运行 `main.exe`

### 方式二：从源码编译

见下方 [自行编译](#自行编译) 部分。

## 💻 使用方法

### 第一步：启动台式机端（Host）

1. 从 `host/dist/` 文件夹启动 `main.exe`
2. 配置设置：
   - **Host**: `0.0.0.0`（默认，监听所有网络接口）
   - **Port**: `9999`（默认）
   - **Monitor**: 选择要推流的显示器（1、2等）
   - **FPS**: 目标帧率（推荐30-120）
   - **Quality**: JPEG质量（1-100，默认90）
   - **Width/Height**: 目标分辨率（默认1920×1080）
   - **Scale Method**: 选择缩放算法
   - **Sharpen**: 可选的图像锐化
3. 点击 **"Start Server"**
4. 显示会自动扩展到虚拟显示器

### 第二步：启动笔记本端（Client）

1. 从 `client/dist/` 文件夹启动 `main.exe`
2. 输入台式机的IP地址
   - 在台式机上运行 `ipconfig` 查看IP地址
   - 查找"IPv4 地址"，通常是 `192.168.x.x` 格式
3. 输入端口号（默认：`9999`）
4. 点击 **"开始接收"**
5. 画面将以全屏模式显示

### 客户端控制

- **ESC** 或 **Q**: 退出全屏并断开连接
- **F**: 切换全屏模式

### 停止推流

1. 客户端：按 ESC 或 Q，或关闭窗口
2. 主机端：点击 **"Stop Server"**
3. 显示会自动恢复为仅电脑屏幕模式

## 🔧 配置说明

### Host 设置

| 设置 | 范围 | 说明 |
|------|------|------|
| Host | IP地址 | 绑定地址（0.0.0.0表示所有接口）|
| Port | 1-65535 | 网络端口（默认：9999）|
| Monitor | 1-10 | 要捕获的显示器编号 |
| FPS | 1-240 | 目标帧率 |
| Quality | 1-100 | JPEG压缩质量 |
| Width | 100-7680 | 目标宽度（像素）|
| Height | 100-4320 | 目标高度（像素）|
| Scale Method | none/lanczos/cubic/area | 缩放算法 |
| Sharpen | none/light/medium/strong | 图像锐化级别 |

### 推荐设置

**追求最佳质量：**
- FPS: 60
- Quality: 90-95
- 分辨率: 1920×1080
- Scale: Lanczos
- Sharpen: Light

**追求最佳性能：**
- FPS: 30
- Quality: 75-80
- 分辨率: 1280×720
- Scale: Area
- Sharpen: None

## 🛠️ 自行编译

### 安装依赖

```bash
pip install PyQt5 qfluentwidgets opencv-python numpy pillow pywin32
```

### 编译 Host
```bash
cd host
pyinstaller --onefile --windowed --icon=cast.ico --add-data "cast.ico;." main.py
```

### 编译 Client
```bash
cd client
pyinstaller --onefile --windowed --icon=cast.png --add-data "cast.png;." main.py
```

编译后的可执行文件将位于各自的 `dist/` 文件夹中。

## 🔍 常见问题

### 编译失败

如果qfluent安装失败请参考qfluentwidget安装手册，关于PyQt5的部分 https://qfluentwidgets.com/pages/install



### 常见故障

**客户端显示"连接失败"：**
- 确保两台设备在同一WiFi网络下
- 检查Windows防火墙是否阻止了端口（9999）- 参考上方端口开放方法
- 验证台式机IP地址是否正确
- 确保台式机服务器正在运行

**FPS低或画面卡顿：**
- 降低目标分辨率
- 降低FPS设置
- 将缩放方法改为"area"
- 禁用锐化
- 检查WiFi信号强度

**虚拟显示器未出现：**
- 重新安装虚拟显示驱动
- 安装驱动后重启计算机
- 检查设备管理器中的显示适配器

**客户端黑屏：**
- 验证显示器编号是否正确
- 尝试切换到不同的显示器
- 检查台式机是否正在推流（查看状态消息）

### 网络配置

如果设备无法连接：
1. 在两台设备上禁用VPN
2. 在Windows防火墙中允许该应用程序
3. 尝试使用手机热点直连而不是路由器WiFi
4. 确认已按照上方说明开放防火墙端口

### 如何查找台式机IP地址

1. 在台式机上按 `Win + R`
2. 输入 `cmd` 并回车
3. 输入 `ipconfig` 并回车
4. 查找"无线局域网适配器 WLAN"或"以太网适配器"
5. 记下"IPv4 地址"，格式类似 `192.168.1.100`

## 📁 项目结构

```
.
├── client/                 # 笔记本端应用
│   ├── dist/
│   │   ├── main.exe       # 客户端可执行文件
│   │   └── cast.png       # 客户端图标（必须放在一起）
│   └── main.py            # 客户端源代码
│
├── host/                  # 台式机端应用
│   ├── dist/
│   │   ├── main.exe       # 主机端可执行文件
│   │   └── cast.ico       # 主机端图标（必须放在一起）
│   ├── host_core.py       # 核心推流逻辑
│   ├── ui_main.py         # UI组件
│   └── main.py            # 主机端入口
│
└── VirtualDisplayDriverController/  # 虚拟显示驱动文件
```

## ⚠️ 重要说明

1. **图标文件**: `.exe` 文件必须与对应的图标文件在同一目录（Host用`cast.ico`，Client用`cast.png`）
2. **虚拟显示驱动**: 在台式机首次使用前必须安装
3. **网络环境**: 两台设备必须在同一WiFi网络下
4. **启动顺序**: 始终先启动台式机端，再启动笔记本端
5. **显示模式**: 台式机端在推流开始时自动切换到扩展显示模式，停止时恢复
6. **防火墙**: 必须在Windows防火墙中开放9999端口（参考上方说明）
7. **仅限Windows**: 本软件目前仅支持Windows系统

## 📝 许可证

本项目使用的虚拟显示驱动来自：https://github.com/VirtualDrivers/Virtual-Display-Driver

---

**享受你的无线副屏吧！🎉**