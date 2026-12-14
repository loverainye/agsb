# 🚀 网络工具集合

**一键部署多种网络工具的综合解决方案**

---

## 📑 目录

- [🛡️ Hysteria2 一键部署工具](#-hysteria2-一键部署工具)
  - [✨ 核心特性](#-核心特性)
  - [🚀 快速开始](#-快速开始)
  - [🔧 技术架构](#-技术架构)
  - [🔥 防火墙配置](#-防火墙配置)
  - [📊 功能详解](#-功能详解)
  - [📥 配置文件下载](#-配置文件下载)
  - [💻 客户端支持](#-客户端支持)
  - [⚠️ 重要说明](#️-重要说明)

- [📦 ArgoSB Python版本](#-argosb-python版本)
  - [📋 使用方法](#-使用方法)
  - [🔧 配置选项](#-配置选项)
  - [📁 文件结构](#-文件结构)
  - [✅ 优势特点](#-优势特点)

- [Streamlit 自动启动](#streamlit-自动启动)

- [🌐 Glitch 网站保活脚本](#-glitch-网站保活脚本)
  - [🔥 主要功能](#-主要功能)
  - [💾 安装与使用](#-安装与使用)
  - [⚙️ 参数说明](#️-参数说明)
  - [🔄 工作原理](#-工作原理)
  - [🖥️ 后台运行](#️-后台运行)

- [🐧 Ubuntu Proot 环境](#-ubuntu-proot-环境)
  - [⚡ 一键安装](#-一键安装)
  - [🎯 功能特点](#-功能特点)
  - [🔄 环境管理](#-环境管理)
  - [📦 预装软件](#-预装软件)

- [👨‍💻 作者信息](#-作者信息)
- [📄 许可证](#-许可证)

---

## 🛡️ Hysteria2 一键部署工具

> **防墙增强版 - 专业的Hysteria2部署脚本，支持多端口配置、Salamander混淆、nginx Web伪装和BBR优化**

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🎯 **一键部署** | 单命令完成所有配置 |
| 🔄 **多端口配置** | 支持生成100个不同端口的节点配置 |
| 🔒 **Salamander混淆** | 自动生成混淆密码，防DPI检测 |
| 🌐 **nginx Web伪装** | TCP端口显示正常企业网站 |
| ⚡ **BBR优化** | 启用BBR拥塞控制算法，提升网络性能 |
| 🔒 **自动HTTPS证书** | 支持Let's Encrypt自动申请和续期 |
| 🔧 **完整清理** | 删除时自动清理所有配置 |
| 📥 **配置下载** | 自动生成并提供多平台配置文件下载 |

### 🚀 快速开始


#### 📥 一键部署
```bash
# 方式一：wget下载
cd ~ && wget https://raw.githubusercontent.com/zhumengkang/agsb/main/nginx-hysteria2.py && python3 nginx-hysteria2.py install --simple --port-range 28888-29999 --enable-bbr


# 方式二：curl下载  
cd ~ && curl -O https://raw.githubusercontent.com/zhumengkang/agsb/main/nginx-hysteria2.py && python3 nginx-hysteria2.py install --simple --port-range 28888-29999 --enable-bbr

```

#### 📥 下载脚本

```bash
# 方式一：wget下载
wget https://raw.githubusercontent.com/zhumengkang/agsb/main/nginx-hysteria2.py

# 方式二：curl下载  
curl -O https://raw.githubusercontent.com/zhumengkang/agsb/main/nginx-hysteria2.py
```

#### ⚡ 最简部署

```bash
# 一键部署 (推荐)
python3 nginx-hysteria2.py install --simple
```

#### 🏆 高性能部署

```bash
# 高位端口 + BBR优化 + 完整防护
python3 nginx-hysteria2.py install --simple --port-range 28888-29999 --enable-bbr
```

#### 🌟 完整配置示例

```bash
# 最强配置：真实域名 + 端口跳跃 + BBR优化
python3 nginx-hysteria2.py install --simple \
  --domain yourdomain.com \
  --use-real-cert \
  --email your@email.com \
  --port-range 28888-29999 \
  --enable-bbr
```

### 📋 基础命令

| 命令 | 功能 |
|------|------|
| `python3 nginx-hysteria2.py help` | 查看帮助 |
| `python3 nginx-hysteria2.py install --simple` | 简化一键部署 |
| `python3 nginx-hysteria2.py status` | 查看状态 |
| `python3 nginx-hysteria2.py client` | 显示客户端配置 |
| `python3 nginx-hysteria2.py del` | 完全删除 |
| `python3 nginx-hysteria2.py fix` | 修复配置 |
| `kk` | **全局管理菜单** (部署后可用) |

### 🎛️ 全局管理菜单 (kk命令)

部署完成后，您可以在任何位置使用 `kk` 命令进入交互式管理菜单：

| 选项 | 功能 | 说明 |
|------|------|------|
| **1** | 查看节点信息 | 显示443端口地址和10个随机v2ray地址 |
| **2** | 查看配置文件 | 显示下载链接和本地配置文件状态 |
| **3** | 查看服务状态 | 检查Hysteria2、nginx和端口监听状态 |
| **4** | 重启服务 | 重启Hysteria2服务 |
| **5** | 查看日志 | 显示最新50行日志信息 |
| **6** | 删除服务 | 完全删除Hysteria2服务和配置 |
| **0** | 退出 | 退出管理菜单 |

```bash
# 使用方法
kk  # 进入管理菜单
```

### 🔧 技术架构

#### 🌟 Hysteria2 核心特性

**基于UDP/QUIC协议**
- ✅ Hysteria2本质是基于UDP协议的代理工具
- ✅ 使用QUIC协议实现快速、可靠的数据传输
- ❌ **不支持TCP转发**，所有流量都通过UDP承载

**支持的功能**
- ✅ **多端口配置**: 生成100个不同端口的节点配置
- ✅ **Salamander混淆**: 防DPI深度包检测
- ✅ **HTTP/3伪装**: 流量伪装成正常HTTP/3访问
- ❌ **FakeTCP**: Hysteria2不支持此功能

#### 🔄 多端口配置原理

```
客户端连接不同端口 (如: 28888, 28889, 28890...)
         ↓
    iptables DNAT转发
         ↓
  Hysteria2监听端口 (如: 443 UDP)
```

#### 🛡️ 双端口伪装策略

```
TCP 443端口 → nginx → 显示正常企业网站
UDP 443端口 → Hysteria2 → 代理服务
```

#### 🔒 防护层次

1. **多端口配置**: 客户端可选择不同端口，防单一端口封锁
2. **Salamander混淆**: 加密流量特征，防DPI检测
3. **HTTP/3伪装**: 流量看起来像正常HTTP/3网站访问
4. **nginx Web伪装**: TCP端口显示正常企业网站
5. **BBR优化**: 提升UDP传输性能和稳定性

### 🔥 防火墙配置

#### 🎯 默认配置 (--simple)

```bash
# UDP端口范围 (Hysteria2多端口)
sudo ufw allow 1024:1074/udp

# TCP端口 (nginx Web伪装)
sudo ufw allow 443/tcp
sudo ufw allow 80/tcp
```

#### ⚙️ 自定义端口范围

```bash
# 如果使用 --port-range 28888-29999
sudo ufw allow 28888:29999/udp  # UDP端口范围
sudo ufw allow 443/tcp          # nginx Web伪装
sudo ufw allow 80/tcp           # HTTP重定向
```

#### 📥 配置下载服务端口

```bash
# 配置文件下载服务（可选）
sudo ufw allow 8080/tcp
```

#### ☁️ 云服务器安全组

如果使用云服务器，还需要在安全组中开放：

- **UDP端口范围**: 1024-1074 (或自定义范围)
- **TCP 443**: HTTPS/nginx
- **TCP 80**: HTTP重定向
- **TCP 8080**: 配置下载服务（可选）

### 📊 功能详解

#### 🔄 多端口配置 (Multi-Port Setup)

**原理**: 使用iptables DNAT规则将端口范围内的流量转发到Hysteria2监听端口

**优势**:
- ✅ 防止单一端口被封锁
- ✅ 增加检测和封锁难度
- ✅ 提高连接稳定性
- ✅ 客户端可选择不同端口

**配置**: `--port-range 起始端口-结束端口`

#### 🔒 Salamander混淆

**原理**: Hysteria2内置的流量混淆算法，加密流量特征

**优势**:
- ✅ 防止DPI深度包检测
- ✅ 隐藏Hysteria2协议特征
- ✅ 降低被识别和封锁的概率

**配置**: 自动生成16位随机密码

#### 🌐 HTTP/3伪装

**原理**: 将Hysteria2流量伪装成正常的HTTP/3网站访问

**优势**:
- ✅ 流量看起来像正常网站访问
- ✅ 降低被监控系统识别的概率
- ✅ 提高隐蔽性

#### 🖥️ nginx Web伪装

**原理**: 在TCP端口部署nginx，显示正常企业网站

**优势**:
- ✅ TCP端口访问显示正常网站
- ✅ 增加迷惑性
- ✅ 双重伪装策略

#### ⚡ BBR优化

**原理**: 启用BBR拥塞控制算法，优化UDP传输性能

**优势**:
- ✅ 提升网络传输速度
- ✅ 降低延迟
- ✅ 优化UDP连接稳定性

### 📁 部署后文件结构

```
~/.hysteria2/
├── cert/                      # SSL证书目录
│   ├── cert.pem              # 证书文件
│   └── key.pem               # 私钥文件
├── config/                   # 配置文件目录
│   └── config.json           # Hysteria2主配置
├── logs/                     # 日志目录
│   └── hysteria.log          # 运行日志
├── web/                      # Web伪装文件
│   ├── index.html            # 伪装网站首页
│   ├── robots.txt            # 搜索引擎文件
│   └── sitemap.xml           # 站点地图
├── configs/                  # 客户端配置目录
│   ├── v2rayn-subscription.txt    # v2rayN多端口订阅
│   ├── multi-port-links.txt       # 多端口配置明文
│   ├── clash.yaml                 # Clash多端口配置
│   └── hysteria2.json             # 官方客户端配置
├── start.sh                  # 启动脚本
├── stop.sh                   # 停止脚本
└── hysteria                  # Hysteria2二进制文件
```

### 📥 配置文件下载

部署完成后，脚本会自动启动HTTP服务器提供配置文件下载：

| 配置类型 | 下载地址 | 说明 |
|----------|----------|------|
| **v2rayN多端口订阅** | `http://你的服务器IP:8080/v2rayn-subscription.txt` | Base64编码订阅文件，包含100个节点 |
| **多端口配置明文** | `http://你的服务器IP:8080/multi-port-links.txt` | 明文链接，便于查看和手动导入 |
| **Clash多端口配置** | `http://你的服务器IP:8080/clash.yaml` | Clash Meta配置，包含多个端口节点 |
| **官方客户端配置** | `http://你的服务器IP:8080/hysteria2.json` | Hysteria2官方客户端JSON配置 |

### 💻 客户端支持

| 平台 | 客户端 | 多端口支持 | 推荐度 | 使用方法 |
|------|--------|------------|--------|----------|
| **Windows** | v2rayN | ✅ | ⭐⭐⭐⭐⭐ | 导入多端口订阅或手动添加节点 |
| **Windows** | Hysteria2官方 | ✅ | ⭐⭐⭐⭐⭐ | 使用官方客户端配置 |
| **Android** | v2rayNG | ✅ | ⭐⭐⭐⭐ | 导入订阅或手动添加节点 |
| **Android** | Hysteria2官方 | ✅ | ⭐⭐⭐⭐⭐ | 使用官方客户端配置 |
| **iOS** | Shadowrocket | ✅ | ⭐⭐⭐⭐ | 手动添加节点 |
| **macOS** | ClashX Meta | ✅ | ⭐⭐⭐⭐ | 导入Clash配置 |
| **Linux** | Hysteria2官方 | ✅ | ⭐⭐⭐⭐⭐ | 使用官方客户端配置 |

#### 📱 客户端配置指南

**🔹 v2rayN用户:**
- **多端口订阅**: 下载v2rayN多端口订阅 → 添加订阅链接
- **手动导入**: 下载多端口配置明文 → 复制链接到v2rayN

**🔹 Clash Meta用户:**
- **多端口配置**: 下载Clash多端口配置，包含多个端口节点

**🔹 官方客户端用户:**
- **官方配置**: 使用官方客户端配置文件

### ⚠️ 重要说明

#### 🎯 技术要点

1. **Hysteria2基于UDP协议**: 不是TCP转发，所有流量通过UDP承载
2. **多端口配置**: 提供100个不同端口的节点，用户可手动选择切换
3. **配置兼容性**: 生成的配置兼容多种客户端
4. **防火墙要求**: 必须开放UDP端口，TCP端口用于Web伪装

#### 🔧 故障排除

| 问题 | 解决方案 |
|------|----------|
| **连接失败** | 检查UDP端口是否开放 |
| **多端口不生效** | 确认使用正确的配置文件 |
| **Web伪装无效** | 检查nginx配置和TCP端口 |
| **混淆连接失败** | 确认客户端混淆密码正确 |

---

## 📦 ArgoSB Python版本

> **无需root权限的Python版本，完全适用于普通用户**

### 📋 使用方法

#### ⚡ 一键安装命令

```bash
# 免费vps免root一键安装hysteria2
cd ~ && curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/hysteria2-v1.py | python3 -

# 免费vps免root一键安装vmess
cd ~ && curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/agsb-v2.py | python3 - install --uuid b1ebd5fc-9170-45d4-9887-a39c9fc65298 --port 49999 --agk CF-token --domain 自己的域名

# wget方式下载
cd ~ && wget https://raw.githubusercontent.com/zhumengkang/agsb/main/agsb.py && python3 agsb.py install

# curl方式下载
cd ~ && curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/agsb.py | python3 -
```

#### 🎯 基础操作

| 命令 | 功能 |
|------|------|
| `python3 agsb.py install` | 安装服务 |
| `agsb` / `python3 agsb.py` | 启动服务 |
| `agsb status` | 查看服务状态 |
| `agsb cat` | 查看单行节点列表 |
| `agsb update` | 升级脚本 |
| `agsb uninstall` / `agsb del` | 卸载服务 |

### 🔧 配置选项

#### 🌍 环境变量设置

```bash
export vmpt=10000              # 指定vmess端口
export uuid=your-uuid          # 指定UUID
export agn=your-domain         # 指定Argo固定域名
export agk=your-token          # 指定Argo授权密钥

python3 agsb.py
```

#### 💻 固定域名安装

```bash
cd ~ && curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/agsb-v2.py | python3 - install --uuid b1ebd5fc-9170-45d4-9887-a39c9fc65298 --port 49999 --agk CF-token --domain 自己的域名
```

### 📁 文件结构

```
~/.agsb/                       # 用户主目录下的隐藏文件夹
├── sing-box                   # sing-box可执行文件
├── cloudflared               # cloudflared可执行文件
├── sb.json                   # sing-box配置文件
├── list.txt                  # 节点信息列表
└── allnodes.txt              # 单行节点列表文件

~/bin/                        # 命令链接目录
└── agsb                      # 命令链接
```

### ✅ 优势特点

| 特性 | 描述 |
|------|------|
| 🔐 **无需root权限** | 普通用户即可使用 |
| 📁 **用户目录安装** | 安装在用户主目录下的隐藏文件夹 |
| 🐍 **现代Python语法** | 使用Python 3编写，语法更现代 |
| 📦 **仅使用标准库** | 无需安装任何额外依赖 |
| 🔄 **保留核心功能** | 保留了原shell脚本的所有功能 |
| 🔗 **便捷命令链接** | 自动创建用户目录下的命令链接 |
| 🛠️ **友好错误处理** | 更友好的错误处理和调试信息 |
| 📋 **节点输出功能** | 提供直接输出节点功能，方便复制使用 |

### 🔧 兼容性提示

- ✅ 需要Python 3环境，无需安装额外依赖
- ✅ 所有文件都安装在用户目录下，不影响系统目录
- ✅ 安装完成后会在`~/bin`目录创建命令链接
- ⚠️ 请确保`~/bin`目录在PATH环境变量中

---

## Streamlit 自动启动

`upload-yuancheng.py` 是 Streamlit 入口。打开应用页面后，脚本在后台启动 `agsb-v2.py`；私有应用需先登录。只有 Uvicorn 日志时，先确认页面已加载。SSH 使用官方 Tailscale 二进制程序，启用方式和身份恢复配置见下文；应用日志会输出 `Tailscale SSH connection: ssh ...`。连接命令不写入 TXT 文件，也不上传到第三方文件服务。

### Enzonic Deploy

Enzonic 直接部署代理应使用 [Node.js Server 专用目录](deploy/enzonic/README.md)：
Root directory 设为 `deploy/enzonic`，Framework 选择 `Node.js`。此入口直接运行
sing-box 并转发 WebSocket，独立于根目录的 Python/Streamlit 和 Functions 入口。

独立容器代理使用 [Dockerfile.enzonic](Dockerfile.enzonic) 和
[专用部署说明](ENZONIC-CONTAINER.md)，不启动 Streamlit，并保持以下原 Python/Streamlit
入口及依赖原样。容器部署需要平台支持 Dockerfile；此前 Enzonic 构建器明确提示暂不支持，
不能用 Python/Functions preset 代替容器部署。

原 Enzonic Python 入口 `main.py:app` 会被平台识别为 Functions；它依赖内部 Streamlit 页面执行来启动代理，实测可能返回 HTML `200` 而非 WebSocket `101`。文件作为旧部署方式保留，Enzonic 应改用上述 Node.js Server。原 `Dockerfile` 也继续保留其 Streamlit 启动方式。环境变量和密钥应在各自部署项目中配置，不要写入仓库。

如果部署面板没有自动识别端口，使用 `PORT` 作为 Web/健康检查端口，不要把 `SINGBOX_PORT` 填成同一个值。Enzonic 的 Hobby 服务器会在空闲后休眠；需要持续保持隧道或 Tailscale 节点在线时，应使用不休眠的计划。Node.js 运行日志应出现 `Enzonic Server ready`，且 `/healthz` 返回 `204`。

Enzonic Node.js Server 的 HTTPS 入口直接转发 VMess WebSocket：`/768d7e6c-vm`（使用实际 UUID 前 8 位）转到 `SINGBOX_PORT`，根路径为健康检查。客户端使用地址 `agsb.enzonic.dev`、端口 `443`、TLS 开启、WebSocket 路径 `/768d7e6c-vm`、SNI `agsb.enzonic.dev`。Cloudflare 域名 `idx.myunti.top` 仍按原隧道配置使用。

Upterm 也会自动启动，作为独立的备用 SSH 通道。使用仓库内的 v0.33.0 Linux amd64/arm64 二进制，校验后复制到 `~/upterm`，不从网络下载；应用日志直接输出 `Upterm SSH connection: ssh ...`。已有会话在重跑时复用，页面执行结束后保持后台运行。`--no-install` 仅跳过 ArgoSB，仍启动 Upterm；ArgoSB/Tailscale 启动失败时也继续尝试 Upterm。

沿用此前允许持有连接命令的人加入 shell 的配置。需要限制连接者时，可设置 `UPTERM_AUTHORIZED_USER`、`UPTERM_AUTHORIZED_KEY` 或 `UPTERM_AUTHORIZED_KEYS`。Upterm 与 Tailscale 的连接命令分别显示在应用日志中。

通过环境变量或 Streamlit Secrets 配置：

```bash
export UUID="your-uuid"
export PORT=19999          # Streamlit/旧部署模式中的代理端口
export AGK="your-cloudflare-tunnel-token"
export DOMAIN="your.domain.example"
```

Enzonic/Docker 部署时由平台提供 Web 端口，因此建议单独设置代理端口：

```bash
export SINGBOX_PORT=19999
# PORT 由 Enzonic 注入；不要把它设置为 SINGBOX_PORT
```

Streamlit 默认使用 sing-box 内置的 `cloudflared` 入站，Cloudflare Tunnel 和 VMess 共用同一个 sing-box 进程；可选的 Tailscale 由独立 `tailscaled` 提供。隧道继续从 `AGK` 获取 token；`PORT` 是 sing-box 本地端口（未设置时默认 `49999`），`DOMAIN` 是 Cloudflare 的 Public Hostname。在 Cloudflare Zero Trust 中将现有 `DOMAIN` 路由保持为 `http://localhost:PORT`（例如 `PORT=19999` 时为 `http://localhost:19999`），路径规则可以保持 `*`。token 只连接已有的远程管理隧道，不会自动创建或修改 Public Hostname 路由。Streamlit 启动不修改 crontab。

内置隧道要求 sing-box ≥ 1.14.0 且包含 `with_cloudflared`，启动前会检查版本、编译标签和配置。默认自动选择协议，先尝试 QUIC，必要时回退到 HTTP/2；使用容器 DNS 解析控制服务、边缘节点和源站。`AGK` 仅在启动时注入匿名配置输入，不写进 `sb.json`、启动脚本或命令行，也会从 sing-box 子进程环境中移除。应用重跑会复用配置相同的进程；token、域名或 Tailscale 配置改变时重新启动。迁移时停止本安装目录中旧的独立 cloudflared，之后不再下载或启动该进程。

Streamlit 应用日志持续显示 `Cloudflare:` 启动进度以及 `inbound/cloudflared[cloudflare-tunnel]` 的连接、重试和路由更新信息；完整日志位于 `~/.agsb/sb.log`。看到 `connected to ...` 表示边缘连接注册成功，`updated ingress configuration ...` 表示已收到远端路由配置；本地进程启动成功本身不能确认公网可用。内置隧道注册可能使 sing-box 启动耗时增加，安装脚本最多等待 120 秒，并每隔 15 秒输出等待进度。

直接使用仓库中的安装脚本时，可通过 `python3 agsb-v2.py install --embedded-cloudflare --no-autostart --uuid "$UUID" --port "$PORT" --domain "$DOMAIN"` 启用同样的内置模式，运行和重启时需注入 `AGK`。不加此参数时保留原来的独立 cloudflared 和 Quick Tunnel 安装方式。

### 可选：官方 Tailscale SSH、出口节点和 App Connector

在上述配置之外注入环境变量（或 Streamlit Secrets 顶层字段）：

```bash
export TAILSCALE_AUTH_KEY="tskey-auth-..."
export TAILSCALE_HOSTNAME="streamlit-agsb"  # 可选；恢复快照时默认使用快照中的名称
export TAILSCALE_EPHEMERAL="false"         # 复用节点身份；全新注册默认 true
export TAILSCALE_ADVERTISE_TAGS="tag:app-connector"  # 可选，须先配置 tagOwners
```

设置 `TAILSCALE_AUTH_KEY` 或下文的 `TAILSCALE_STATE_KEY` 后，安装脚本从 `pkgs.tailscale.com` 下载固定版本 **1.104.1** 的官方 `tailscale` / `tailscaled`，校验归档 SHA-256 后安装到 `~/.agsb/bin/`，支持 Linux amd64、arm64；已安装且校验通过时复用。Tailscale 不再使用 sing-box endpoint，也不要求 sing-box 包含 `with_tailscale`。

二进制与 `~/.agsb/tailscale/` 身份目录使用不同路径。旧版误把 CLI 安装到 `~/.agsb/tailscale` 时，升级会验证它与新 CLI 的哈希一致，再移动至 `~/.agsb/bin/tailscale-legacy`，让出身份目录路径。已有身份目录及加密快照继续复用；同名未知文件会保留并报错提示检查。

启动时先恢复当前配置并等待已有身份重连。确实需要登录时，启动器通过私有 Unix socket 传递环境变量中的 auth key，保留主机名、SSH、标签及 App Connector 路由；不会用 `tailscale up --reset` 清空这些设置。恢复节点短暂显示 `NeedsLogin` 时会先等待，避免立即重新认证。

`tailscaled` 独立运行在 `--tun=userspace-networking` 模式，使用私有 Unix socket 和原来的 `~/.agsb/tailscale/` 身份目录，无需 root、TUN 或 systemd。启动器启用以下偏好：

```bash
# 由启动器设置；不要另起一个使用相同身份的 tailscaled。
"$HOME/.agsb/bin/tailscale" --socket="$HOME/.agsb/tailscaled.sock" set \
  --advertise-connector --ssh --accept-dns=false --accept-routes=false \
  --hostname=streamlit-agsb
# 未宣告出口路由时再设置一次；以后保留 App Connector 已学习的路由。
"$HOME/.agsb/bin/tailscale" --socket="$HOME/.agsb/tailscaled.sock" set --advertise-exit-node
```

可通过节点 Tailscale IPv4/IPv6 的 TCP `$PORT` 访问 `127.0.0.1:$PORT` 的 VMess/WebSocket 入站。官方用户态网络自动完成本机 TCP 转发，`sb.json` 不再包含 Tailscale 转发规则。VMess 继续监听回环地址，`PORT=22` 会与 Tailscale SSH 冲突。普通用户运行的 Tailscale SSH 登录为该进程用户，Streamlit 中通常为 `appuser`。

**到节点其他本机服务端口的访问由 Tailscale ACL/grants 控制。** 旧版 sing-box 的私网拒绝规则不再处理 Tailscale 流量；请在 tailnet 策略中明确允许所需端口，例如 TCP 22、`$PORT`，以及 App Connector 的 TCP/UDP 53。

#### 启用按域名分流

`--advertise-connector` 只让节点具备 App Connector 能力。还需在 Tailscale 管理端：

1. 定义 `tag:app-connector` 的 `tagOwners`，给节点分配该标签。可以使用上述 `TAILSCALE_ADVERTISE_TAGS`，也可以在管理控制台手动分配；未设置变量时保留已有标签。
2. 在 **Apps** 中添加要分流的应用/域名，并选择该连接器；也可配置策略中的 `nodeAttrs`。
3. 配置路由自动批准和流量 grants。参见 [App Connector 策略示例](examples/tailscale-app-connector-policy.example.jsonc)，将示例片段合并到自己的策略。
4. 客户端启用 Tailscale DNS 和接受路由，并取消全局出口节点：

```bash
sudo tailscale set --exit-node= --accept-routes=true --accept-dns=true
```

匹配应用域名的 DNS 查询让连接器学习并宣告目标 IP 路由，客户端再通过连接器访问这些 IP；其他流量继续使用本地网络。多个域名共用同一 IP 时，也可能一起走连接器。客户端绕过 Tailscale DNS 的独立 DoH 配置可能影响域名学习。详见 [官方 App Connector 配置说明](https://tailscale.com/docs/features/app-connectors/how-to/setup)。

#### Android 客户端

服务端标签、应用域名和路由授权配置完成后，在 Android 上安装官方 Tailscale，登录同一 tailnet 并开启连接。Android 默认接受子网路由，无需执行 Linux 的 `tailscale set` 命令，也无需在手机上宣告连接器。

在客户端将 **Exit node / 出口节点** 设为 **None / 无**，并保持 **Use Tailscale DNS settings** 启用；若版本提供 **Use Tailscale subnets / 接受子网路由** 开关，也应保持启用。要让普通应用使用此分流路径，不要在 Tailscale 的应用排除设置中排除它们。此方案直接使用 Tailscale VPN，无需导入 VMess 节点。

测试时直接打开策略中配置的应用或网站；其他目标继续走手机原有网络。若域名学习没有触发，先关闭浏览器的独立安全 DNS/DoH，将 Android 私人 DNS 改为自动或关闭，再重新连接 Tailscale、重启被测应用。Android 通常只能同时使用一个 VPN，测试时停用其他代理 VPN。客户端偏好参见 [Tailscale 官方说明](https://tailscale.com/docs/features/client/manage-preferences)。

#### 使用全局出口或 VMess

出口节点仍需在 [Tailscale 管理控制台](https://login.tailscale.com/admin/machines) 的路由设置中批准 **Use as exit node**，并在客户端选择它：

```bash
sudo tailscale set --exit-node=100.122.80.77  # 替换为控制台显示的节点 IP
sudo tailscale set --exit-node=             # 取消全局出口
```

自定义策略需允许客户端访问 `autogroup:internet`。选中出口后，TCP/UDP 上网流量经 Tailscale 和容器网络出站，无需 VMess。IPv6 公网出口取决于容器本身的 IPv6 出网能力。

使用 daed 等代理客户端时，机器先加入同一 tailnet。VMess 服务器填节点 Tailscale IP 或 MagicDNS 名称，端口填 `$PORT`，UUID 不变，WebSocket 路径为 `/UUID前8位-vm`，关闭 TLS；Tailscale 提供链路加密。Cloudflare 域名节点仍按原配置连接。

Auth Key 仅在需要登录时从环境变量读取，通过 `tailscale up --auth-key=file:/dev/stdin` 的标准输入传递，不写入配置、脚本或命令行。已恢复身份不重复使用 Auth Key 注册。密钥及继承的 `SUDO_*` 变量会从二进制子进程环境移除。临时模式使用 `--state=mem:`；持久模式使用原来的 `tailscaled.state`，迁移时不删除身份，并把旧 SSH 主机密钥复制到官方 `ssh/` 目录以保留指纹。

#### 从仓库中的加密快照恢复节点

仓库中的 `tailscale-state.enc` 是 AES-256-GCM 加密身份快照，包含 `tailscaled.state` 和 SSH 主机密钥（兼容旧版根目录密钥和官方 `ssh/` 子目录），不包含日志、缓存或 Taildrop 文件。加密密钥单独放到 Streamlit Secrets 顶层字段：

```toml
TAILSCALE_STATE_KEY = "单独保存的32字节base64url加密密钥"
TAILSCALE_HOSTNAME = "streamlit-agsb"
TAILSCALE_EPHEMERAL = "false"
```

启动前验证并解密快照，恢复到 `~/.agsb/tailscale/`；目录权限为 `0700`，身份文件为 `0600`。本地已有同一身份时保留较新的本地状态。密钥缺失、密文被篡改或本地身份冲突时停止启动，不自动回退注册新节点。密钥不写入配置、启动脚本或命令行，并从服务二进制子进程环境中移除；`requirements.txt` 提供 `cryptography` 加密依赖。

恢复模式默认使用快照中的 hostname，并关闭临时节点；可只配置 `TAILSCALE_STATE_KEY` 来恢复已有节点，不必用 Auth Key 注册。若仍保留 `TAILSCALE_AUTH_KEY`，它必须对应非临时节点。**现有节点如果在 Tailscale 控制台中仍为 Ephemeral，仅将配置改成 `false` 不能保证它不被服务端自动清理**；需要先完成非临时节点注册，再导出最终身份快照。不要同时运行使用同一份身份快照的多个实例。

快照是一次导出，不会自动把运行期间更新的身份推回 Git。节点重新认证或密钥轮换后，需用同一密钥重新导出密文并更新仓库：

```bash
# TAILSCALE_STATE_KEY 从安全环境注入。
python3 tailscale_state.py export --state-dir "$HOME/.agsb/tailscale" \
  --hostname streamlit-agsb --output tailscale-state.enc
# 新建快照时可用 python3 tailscale_state.py keygen 生成独立密钥。
```

仅把生成的 `.enc` 文件放入仓库。Tailscale 后台删除或过期的节点、过时快照均不能保证恢复原 IP；加密快照不会绕过控制台认证状态。未启用加密快照的部署仍可使用 Auth Key 注册临时节点，移除所有 Tailscale 密钥后，下次执行会停止独立 Tailscale 服务。

sing-box 配置及注释见 [代理配置示例](examples/sb.tailscale-proxy.example.jsonc)，其中只保留 VMess 和内置 Cloudflare Tunnel；Tailscale 参数由独立启动器管理。

应用日志持续转发 `~/.agsb/tailscale.log` 中的启动、认证、连接器诊断及 `Tailscale SSH connection: ssh ...` 命令。完整代理和隧道日志位于 `~/.agsb/sb.log`。节点在线、配置完成后才输出就绪标记；认证或子进程失败会显示错误，应用下次执行时重新尝试启动。

连接电脑先登录同一 tailnet，启用 MagicDNS，并在策略中允许 TCP 22 及 SSH 登录到日志中的用户，再执行 `ssh appuser@streamlit-agsb`（或使用控制台显示的 IP）。连接器是标签节点，SSH 策略的 `dst` 应使用对应标签；`autogroup:self` 可能不适用。实际名称有重名后缀时，以控制台或日志中的完整 DNS 名称为准。详见 [Tailscale SSH 策略](https://tailscale.com/kb/1193/tailscale-ssh)。

## 🌐 Glitch 网站保活脚本

> **模拟真人浏览行为，防止 Glitch 项目休眠**

### 🔥 主要功能

| 功能 | 描述 |
|------|------|
| 🤖 **模拟真人浏览** | 防止被识别为机器人 |
| ⏰ **自定义访问间隔** | 支持自定义访问间隔时间 |
| 🧠 **智能会话管理** | 模拟真实用户访问模式 |
| 🌐 **多User-Agent支持** | 支持多种浏览器和设备 |
| 💾 **自动缓存处理** | 自动处理缓存和ETag，减少服务器负担 |
| 📝 **完整日志记录** | 完整的日志记录功能 |
| 🔧 **命令行参数** | 支持通过命令行参数自定义配置 |

### 💾 安装与使用

#### 📦 安装依赖

```bash
pip install requests
```

#### ⚡ 一键安装并运行

```bash
# 使用curl - 默认URL
curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/cron-glitch.py | python3 -

# 使用curl - 指定URL
curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/cron-glitch.py | python3 - -u https://your-project-name.glitch.me

# 使用curl - 指定URL和访问间隔
curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/cron-glitch.py | python3 - --url https://your-project-name.glitch.me --interval 30-180
```

#### 📥 下载方式

```bash
# 使用wget下载
wget https://raw.githubusercontent.com/zhumengkang/agsb/main/cron-glitch.py -O glitch.py

# 使用curl下载
curl -fsSL https://raw.githubusercontent.com/zhumengkang/agsb/main/cron-glitch.py -o glitch.py
```

#### 🎯 基本使用

```bash
# 默认设置运行
python3 glitch.py

# 指定目标URL
python3 glitch.py -u https://your-project-name.glitch.me

# 自定义访问间隔（30-180秒）
python3 glitch.py -i 30-180

# 显示详细日志
python3 glitch.py -v
```

### ⚙️ 参数说明

| 参数 | 长参数 | 描述 | 默认值 |
|------|--------|------|--------|
| `-u URL` | `--url URL` | 要访问的目标 URL | `https://seemly-organized-thing.glitch.me/` |
| `-i INTERVAL` | `--interval INTERVAL` | 请求间隔范围(秒)，格式："最小值-最大值" | `"60-240"` |
| `-v` | `--verbose` | 显示详细日志 | - |
| `-b` | `--background` | 在后台运行 | - |
| `-l` | `--list` | 列出正在运行的实例 | - |
| `-s` | `--stop` | 停止所有运行的实例 | - |
| `-d` | `--delete` | 删除指定 URL 的会话记录 | - |
| `-c` | `--clear-all` | 清除所有会话记录 | - |

### 🔄 工作原理

1. **随机时间间隔**: 在指定的时间间隔内随机选择一个时间点发送请求
2. **浏览器指纹模拟**: 每次请求都会使用不同的浏览器指纹信息
3. **会话状态保持**: 会话管理系统保持 Cookie 和会话状态
4. **ETag缓存支持**: 支持 ETag 缓存机制，减少服务器负担
5. **人类行为模拟**: 模拟人类浏览行为，如滚动、点击等

### 🖥️ 后台运行

#### 🚀 内置后台功能

脚本提供了内置的后台运行功能，**不依赖外部的nohup命令**，在各种环境下都能正常工作。

```bash
# 在后台运行（默认URL）
python3 glitch.py -b

# 在后台运行并指定URL
python3 glitch.py -b -u https://your-project-name.glitch.me

# 在后台运行并指定URL和访问间隔
python3 glitch.py -b -u https://your-project-name.glitch.me -i 30-180
```

#### 🔧 管理后台进程

```bash
# 列出所有正在运行的脚本实例
python3 glitch.py -l

# 停止所有正在运行的脚本实例
python3 glitch.py -s
```

#### 📄 查看日志

```bash
# 查看完整日志
cat glitch.log

# 实时查看日志更新
tail -f glitch.log
```

#### ⚠️ 注意事项

- 脚本会在当前目录创建 `cookies` 文件夹存储会话信息
- 日志会同时输出到控制台和 `requests.log` 文件
- 为避免 Glitch 项目休眠，建议将访问间隔设置在 5 分钟以内
- 使用 Ctrl+C 可以随时中断脚本运行

---

## 🐧 Ubuntu Proot 环境

> **无需root权限的完整Ubuntu环境**

### ⚡ 一键安装

```bash
# wget方式
cd ~ && wget https://raw.githubusercontent.com/zhumengkang/agsb/main/root.sh && chmod +x root.sh && ./root.sh

# curl方式
cd ~ && curl -sSL https://raw.githubusercontent.com/zhumengkang/agsb/main/root.sh -o root.sh && chmod +x root.sh && ./root.sh
```

### 🎯 功能特点

| 特性 | 描述 |
|------|------|
| 🔍 **自动架构检测** | 支持x86_64和aarch64架构 |
| 🐧 **Ubuntu 20.04基础** | 下载并安装Ubuntu 20.04基础系统 |
| 🌐 **自动DNS配置** | 自动配置DNS服务器 |
| 📦 **软件源更新** | 更新软件源为Ubuntu 22.04 (Jammy) |
| 👤 **用户目录创建** | 自动创建与物理机用户同名的用户目录 |
| 🛠️ **开发工具安装** | 安装常用开发工具和软件包 |
| 🎨 **美观界面** | 彩色界面和提示信息 |
| 🔐 **无需root权限** | 普通用户即可使用 |
| 🗑️ **一键删除** | 支持一键删除所有配置和文件 |

### 🔧 基本命令

| 命令 | 功能 |
|------|------|
| `./root.sh` | 安装Ubuntu Proot环境 |
| `./root.sh del` | 删除所有配置和文件 |
| `./root.sh help` | 显示帮助信息 |
| `./start-proot.sh` | 启动Proot环境 |

### 🔄 环境管理

#### 🚀 进入Proot环境

**首次安装**: 安装时会询问是否立即启动proot环境

**再次进入**:
```bash
./start-proot.sh
```

#### 🚪 退出Proot环境

在proot环境中执行：
```bash
exit
```

#### 🔍 环境识别

在proot环境中，命令提示符会显示为`proot-ubuntu:/当前目录$`的形式

#### 🗑️ 删除环境

```bash
./root.sh del
```

### 📦 预装软件

脚本会自动安装以下软件包：

#### 🔧 基础工具
- `curl`, `wget`, `git`
- `vim`, `nano`
- `zip`, `unzip`
- `tree`

#### 🖥️ 系统工具
- `htop`, `tmux`
- `net-tools`
- `iproute2`
- `cron`

#### 💻 开发环境
- `python3`, `python3-pip`
- `nodejs`, `npm`
- `build-essential`

#### 🔒 系统组件
- `sudo`
- `locales`
- `ca-certificates`
- `gnupg`
- `lsb-release`
- `podman`

### 🔧 常见问题解决

#### ❌ Proot环境无法正常启动

**检查项目**:
1. 是否有足够的磁盘空间
2. 是否有网络连接
3. 系统架构是否受支持

**解决方案**:
```bash
./root.sh del
./root.sh
```

#### 🌐 在proot环境中无法访问网络

**DNS配置修复**:
```bash
echo "nameserver 1.1.1.1" > /etc/resolv.conf
echo "nameserver 8.8.8.8" >> /etc/resolv.conf
```

---

## 👨‍💻 作者信息

| 平台 | 链接 |
|------|------|
| **作者** | 康康 |
| **GitHub** | https://github.com/zhumengkang/ |
| **YouTube** | https://www.youtube.com/@康康的V2Ray与Clash |
| **Telegram** | https://t.me/+WibQp7Mww1k5MmZl |

---

## 📄 许可证

本项目基于 **MIT License** 开源 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 支持与贡献

- ⭐ 如果您喜欢这个项目，请在GitHub上给我一个Star
- 📺 欢迎关注我的YouTube频道获取最新教程
- 💬 如有问题或建议，欢迎通过GitHub Issues或Telegram群组联系我
- 🤝 欢迎提交Pull Request贡献代码

---

## 🏆 赞助商

[![Powered by DartNode](https://dartnode.com/branding/DN-Open-Source-sm.png)](https://dartnode.com "Powered by DartNode - Free VPS for Open Source")

---

**⚠️ 免责声明**: 此工具仅供学习和技术研究使用，请遵守当地法律法规。
