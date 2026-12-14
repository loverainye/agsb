# Enzonic Node.js Server

在 Enzonic 使用 **Node.js / Server** 运行此目录。它不依赖 Docker、Python、Streamlit
或 Functions。原仓库根目录的 Streamlit 入口和依赖保持原样。

项目设置：

```text
Production branch: codex/enzonic-server
Root directory: deploy/enzonic
Framework preset: Node.js
Node.js: 22
Install command: npm ci
Build command: npm run build
Output directory: 留空，使用 Node.js preset
Start: npm start（平台从 package.json 自动识别）
```

环境变量沿用 `UUID`、`SINGBOX_PORT=19999`。`PORT` 由平台注入，是 HTTP/WebSocket
服务端口，不能与 `SINGBOX_PORT` 相同。`AGK` 可选，设置后启用 sing-box 内置的
Cloudflare 隧道；Cloudflare 的已有源站规则仍应为 `http://localhost:19999`。

构建会下载官方固定版本 sing-box 1.14.3，并验证 amd64/arm64 发布文件的 SHA-256。
运行时先校验并执行构建产物；若应用目录不能执行，尝试用户目录、应用目录、临时目录
内的独立私有副本，并实际运行配置检查以确认可执行，兼容只读或 `noexec` 挂载。配置通过 stdin 注入，不保存
AGK 到文件或子进程环境，日志自动隐藏 token。

启动后持续运行 sing-box，代理路径为 `/<UUID 前 8 位>-vm`。HTTP `upgrade` 事件将
原始握手、WebSocket early data 和后续字节流转发到 `127.0.0.1:SINGBOX_PORT`。
普通 HTTP 访问该路径返回 `426`，防止把网页 `200` 误判为 WebSocket 可用。
`/healthz` 在后端监听就绪后返回 `204`，启动中返回 `503`。子进程退出时整个服务以
非零状态停止；SIGTERM/SIGINT 会关闭连接并停止子进程。

客户端连接方式：地址/SNI/Host 使用实际 Enzonic 域名，端口 `443`，TLS 开启，
传输 `ws`，路径 `/<UUID 前 8 位>-vm`。平台终止公网 TLS，内部仍为普通 WebSocket。

本地验证：

```bash
npm ci
npm test
npm run build
UUID=your-uuid PORT=8080 SINGBOX_PORT=19999 npm start
```

测试时可以用 `SINGBOX_BINARY` 指向已有的官方可执行文件。Hobby Server 空闲
15 分钟可能休眠；新连接的冷启动与长期在线能力受平台计划限制。
