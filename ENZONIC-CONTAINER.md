# Enzonic 独立容器代理

此部署目标与原 Streamlit 代码共用同一分支，但使用独立的 `Dockerfile.enzonic` 和
`enzonic_container.py`。原 `upload-yuancheng.py`、`agsb-v2.py`、`requirements.txt`、
`Dockerfile` 和 Functions 入口均保持原样。

镜像只运行 Python 标准库网关和 sing-box，不安装或启动 Streamlit/FastAPI，也不会
启动原 Streamlit 的 Upterm/Tailscale 会话管理。sing-box 二进制在构建时从官方
`ghcr.io/sagernet/sing-box:v1.14.3` 镜像复制，不在每次启动时下载。

## 构建和运行

在仓库根目录执行：

```bash
docker build -f Dockerfile.enzonic -t agsb-container .
docker run -d --name agsb-container --restart unless-stopped \
  -p 8080:8080 \
  -e PORT=8080 \
  -e SINGBOX_PORT=19999 \
  -e UUID="$UUID" \
  agsb-container
docker logs -f agsb-container
```

`UUID` 必须是有效的 VMess UUID。`PORT` 是容器公网 HTTP/WebSocket 入口，默认
`8080`；`SINGBOX_PORT` 是 sing-box 内部端口，默认 `19999`。两者不能相同。
健康检查路径 `/healthz` 返回 `204`，其他路径返回 `404`；根路径 `/` 也支持健康检查。
sing-box 启动失败或运行中退出时，网关以非零退出码停止，由容器平台重启。
SIGTERM/SIGINT 会关闭网关并停止子进程。运行日志直接写入容器 stdout。

## Enzonic 面板

只有平台提供 **Container/Dockerfile** 构建入口时，才可以将本目标部署为容器：

- 仓库/分支：`loverainye/agsb` / `codex/enzonic-container`（独立发布，避免触发原 `main` 的自动部署）。
- 构建上下文：仓库根目录 `.`。
- Dockerfile：`Dockerfile.enzonic`。
- 启动命令：使用镜像默认命令。
- HTTP 服务端口：平台注入的 `PORT`，或平台允许指定时使用 `8080`。
- 环境变量：`UUID`、`SINGBOX_PORT=19999`。
- 健康检查：`/healthz`；冷启动宽限建议至少 `120` 秒。

**Python/FastAPI preset 仍然是 Functions，不会因为存在 Dockerfile 而变成容器。**
此前 Enzonic 的构建日志明确返回 `Dockerfile projects are not supported yet`。
若面板仍无容器入口，需要等待平台支持或选择支持 Docker 的运行环境；更换 Git
分支不能解除平台限制。这里的容器文件不表示当前 Enzonic 项目已经切换或上线。

当平台将 `https://agsb.enzonic.dev:443` 转发到容器 `PORT` 并支持 WebSocket Upgrade
后，客户端使用：

```text
地址：agsb.enzonic.dev
端口：443
TLS：开启（平台终止 TLS）
SNI / WebSocket Host：agsb.enzonic.dev
WebSocket 路径：/<UUID 前 8 位>-vm
VMess UUID：与服务端 UUID 环境变量相同
```

公网 `443` → 容器 `PORT` → `127.0.0.1:SINGBOX_PORT`。无需公开内部 `19999`。

## 可选 Cloudflare 隧道

若注入 `AGK`，容器继续使用 sing-box 内置的 Cloudflare Tunnel。
不设置 `AGK` 则只运行平台域名入口，不创建 Quick Tunnel，也不会交互式要求 token。
Cloudflare 的远程 Public Hostname 源站仍指向 `http://localhost:19999`
（以实际 `SINGBOX_PORT` 为准）。`DOMAIN` 不会自动修改该远端路由。

token 只在运行时注入匿名配置输入，不写入镜像、命令行或持久 JSON，日志会隐藏环境
中的密钥。可以通过 `docker run --env-file /path/to/private.env ...` 注入这些变量。
