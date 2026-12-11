#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import json
import random
import time
import shutil
import re
import base64
import socket
import subprocess
import platform
from datetime import datetime
import uuid
from pathlib import Path
import urllib.request
import ssl
import tempfile
import argparse
import shlex
import textwrap
import signal

# 全局变量
INSTALL_DIR = Path.home() / ".agsb"  # 用户主目录下的隐藏文件夹，避免root权限
CONFIG_FILE = INSTALL_DIR / "config.json"
SB_PID_FILE = INSTALL_DIR / "sbpid.log"
ARGO_PID_FILE = INSTALL_DIR / "sbargopid.log"
GATEWAY_PID_FILE = INSTALL_DIR / "gatewaypid.log"
GATEWAY_SCRIPT_FILE = INSTALL_DIR / "gateway.py"
TUNNEL_TOKEN_FILE = INSTALL_DIR / "tunnel_token"
LIST_FILE = INSTALL_DIR / "list.txt"
LOG_FILE = INSTALL_DIR / "argo.log"
DEBUG_LOG = INSTALL_DIR / "python_debug.log"
CUSTOM_DOMAIN_FILE = INSTALL_DIR / "custom_domain.txt" # 存储最终使用的域名

# 添加命令行参数解析
def parse_args():
    parser = argparse.ArgumentParser(description="ArgoSB Python3 一键脚本 (支持自定义域名和Argo Token)")
    parser.add_argument("action", nargs="?", default="install",
                        choices=["install", "status", "update", "del", "uninstall", "cat"],
                        help="操作类型: install(安装), status(状态), update(更新), del(卸载), cat(查看节点)")
    parser.add_argument("--domain", "-d", dest="agn", help="设置自定义域名 (例如: xxx.trycloudflare.com 或 your.custom.domain)")
    parser.add_argument("--uuid", "-u", help="设置自定义UUID")
    parser.add_argument("--port", "-p", dest="vmpt", type=int, help="设置自定义Vmess端口")
    parser.add_argument("--agk", "--token", dest="agk", help="设置 Argo Tunnel Token (用于Cloudflare Zero Trust命名隧道)")
    parser.add_argument("--ssh-file", dest="ssh_file", help="通过同一隧道公开的 SSH 会话文件")
    parser.add_argument("--public-port", dest="public_port", type=int, help="Cloudflare origin/gateway 端口")
    parser.add_argument("--no-autostart", action="store_true", help="跳过 crontab 自启动配置")
    parser.add_argument("--embedded-cloudflare", action="store_true", help="使用 sing-box 内置 Cloudflare 命名隧道（需要 AGK 和 sing-box >= 1.14）")

    return parser.parse_args()

# 网络请求函数
def http_get(url, timeout=10):
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as response:
            return response.read().decode('utf-8')
    except Exception as e:
        print(f"HTTP请求失败: {url}, 错误: {e}")
        write_debug_log(f"HTTP GET Error: {url}, {e}")
        return None

def download_file(url, target_path, mode='wb'):
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, context=ctx) as response, open(target_path, mode) as out_file:
            shutil.copyfileobj(response, out_file)
        return True
    except Exception as e:
        print(f"下载文件失败: {url}, 错误: {e}")
        write_debug_log(f"Download Error: {url}, {e}")
        return False

# 脚本信息
def print_info():
    print("\033[36m╭───────────────────────────────────────────────────────────────╮\033[0m")
    print("\033[36m│             \033[33m✨ ArgoSB Python3 自定义域名版 ✨              \033[36m│\033[0m")
    print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    print("\033[36m│ \033[32m作者: 康康                                                  \033[36m│\033[0m")
    print("\033[36m│ \033[32mGithub: https://github.com/zhumengkang/                    \033[36m│\033[0m")
    print("\033[36m│ \033[32mYouTube: https://www.youtube.com/@康康的V2Ray与Clash         \033[36m│\033[0m")
    print("\033[36m│ \033[32mTelegram: https://t.me/+WibQp7Mww1k5MmZl                   \033[36m│\033[0m")
    print("\033[36m│ \033[32m版本: 25.7.0 (支持Argo Token及交互式输入)                 \033[36m│\033[0m")
    print("\033[36m╰───────────────────────────────────────────────────────────────╯\033[0m")

# 打印使用帮助信息
def print_usage():
    print("\033[33m使用方法:\033[0m")
    print("  \033[36mpython3 script.py\033[0m                     - 交互式安装或启动服务")
    print("  \033[36mpython3 script.py install\033[0m             - 安装服务 (可配合参数)")
    print("  \033[36mpython3 script.py --agn example.com\033[0m   - 使用自定义域名安装")
    print("  \033[36mpython3 script.py --uuid YOUR_UUID\033[0m      - 使用自定义UUID安装")
    print("  \033[36mpython3 script.py --vmpt 12345\033[0m         - 使用自定义端口安装")
    print("  \033[36mpython3 script.py --agk YOUR_TOKEN\033[0m     - 使用Argo Tunnel Token安装")
    print("  \033[36mpython3 script.py status\033[0m              - 查看服务状态和节点信息")
    print("  \033[36mpython3 script.py cat\033[0m                 - 查看单行节点列表")
    print("  \033[36mpython3 script.py update\033[0m              - 更新脚本")
    print("  \033[36mpython3 script.py del\033[0m                 - 卸载服务")
    print()
    print("\033[33m支持的环境变量:\033[0m")
    print("  \033[36mexport vmpt=12345\033[0m                       - 设置自定义Vmess端口")
    print("  \033[36mexport uuid=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx\033[0m - 设置自定义UUID")
    print("  \033[36mexport agn=your-domain.com\033[0m              - 设置自定义域名")
    print("  \033[36mexport agk=YOUR_ARGO_TUNNEL_TOKEN\033[0m       - 设置Argo Tunnel Token")
    print()

# 写入日志函数
def write_debug_log(message):
    try:
        if not INSTALL_DIR.exists():
            INSTALL_DIR.mkdir(parents=True, exist_ok=True)
        with open(DEBUG_LOG, 'a', encoding='utf-8') as f:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            f.write(f"[{timestamp}] {message}\n")
    except Exception as e:
        print(f"写入日志失败: {e}")

# 下载二进制文件
def download_binary(name, download_url, target_path):
    print(f"正在下载 {name}...")
    success = download_file(download_url, target_path)
    if success:
        print(f"{name} 下载成功!")
        os.chmod(target_path, 0o755)
        return True
    else:
        print(f"{name} 下载失败!")
        return False


def choose_gateway_upstream_port(public_port):
    """Choose an internal sing-box port when the public port hosts the gateway."""
    candidates = list(range(public_port + 1, min(public_port + 101, 65536)))
    candidates.extend(range(10000, min(public_port, 10100)))
    for candidate in candidates:
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("127.0.0.1", candidate))
            return candidate
        except OSError:
            continue
        finally:
            probe.close()
    raise RuntimeError("无法为 sing-box 找到内部端口")

# 生成VMess链接
def generate_vmess_link(config):
    vmess_obj = {
        "v": "2",
        "ps": config.get("ps", "ArgoSB"),
        "add": config.get("add", ""),
        "port": str(config.get("port", "443")), # 确保端口是字符串
        "id": config.get("id", ""),
        "aid": str(config.get("aid", "0")), # 确保aid是字符串
        "net": config.get("net", "ws"),
        "type": config.get("type", "none"),
        "host": config.get("host", ""),
        "path": config.get("path", ""),
        "tls": config.get("tls", "tls"),
        "sni": config.get("sni", "")
    }
    vmess_str = json.dumps(vmess_obj, sort_keys=True) # sort_keys确保一致性
    vmess_b64 = base64.b64encode(vmess_str.encode('utf-8')).decode('utf-8').rstrip("=")
    return f"vmess://{vmess_b64}"

# 生成链接
# 生成链接
# 生成链接
def generate_links(domain, port_vm_ws, uuid_str):
    write_debug_log(f"生成链接: domain={domain}, port_vm_ws={port_vm_ws}, uuid_str={uuid_str}")

    ws_path = f"/{uuid_str[:8]}-vm" # 使用UUID前8位作为路径一部分，增加一点变化性
    ws_path_full = f"{ws_path}?ed=2048"
    write_debug_log(f"WebSocket路径: {ws_path_full}")

    hostname = socket.gethostname()[:10] # 限制主机名长度
    all_links = []
    link_names = []
    link_configs_for_json_output = [] # 用于未来可能的JSON输出

    # Cloudflare优选IP和端口
    cf_ips_tls = {
        "104.16.0.0": "443", "104.17.0.0": "8443", "104.18.0.0": "2053",
        "104.19.0.0": "2083", "104.20.0.0": "2087"
    }
    cf_ips_http = {
        "104.21.0.0": "80", "104.22.0.0": "8080", "104.24.0.0": "8880"
    }

    # === TLS节点 ===
    for ip, port_cf in cf_ips_tls.items():
        ps_name = f"VMWS-TLS-{hostname}-{ip.split('.')[2]}-{port_cf}"
        config = {
            "ps": ps_name, "add": ip, "port": port_cf, "id": uuid_str, "aid": "0",
            "net": "ws", "type": "none", "host": domain, "path": ws_path_full,
            "tls": "tls", "sni": domain
        }
        all_links.append(generate_vmess_link(config))
        link_names.append(f"TLS-{port_cf}-{ip}")
        link_configs_for_json_output.append(config)

    # === 非TLS节点 ===
    for ip, port_cf in cf_ips_http.items():
        ps_name = f"VMWS-HTTP-{hostname}-{ip.split('.')[2]}-{port_cf}"
        config = {
            "ps": ps_name, "add": ip, "port": port_cf, "id": uuid_str, "aid": "0",
            "net": "ws", "type": "none", "host": domain, "path": ws_path_full,
            "tls": "" # 非TLS，此项为空
        }
        all_links.append(generate_vmess_link(config))
        link_names.append(f"HTTP-{port_cf}-{ip}")
        link_configs_for_json_output.append(config)
    
    # === 直接使用域名和标准端口的节点 ===
    # TLS Direct
    direct_tls_config = {
        "ps": f"VMWS-TLS-{hostname}-Direct-{domain[:15]}-443", 
        "add": domain, "port": "443", "id": uuid_str, "aid": "0",
        "net": "ws", "type": "none", "host": domain, "path": ws_path_full,
        "tls": "tls", "sni": domain
    }
    all_links.append(generate_vmess_link(direct_tls_config))
    link_names.append(f"TLS-Direct-{domain}-443")
    link_configs_for_json_output.append(direct_tls_config)

    # HTTP Direct
    direct_http_config = {
        "ps": f"VMWS-HTTP-{hostname}-Direct-{domain[:15]}-80",
        "add": domain, "port": "80", "id": uuid_str, "aid": "0",
        "net": "ws", "type": "none", "host": domain, "path": ws_path_full,
        "tls": ""
    }
    all_links.append(generate_vmess_link(direct_http_config))
    link_names.append(f"HTTP-Direct-{domain}-80")
    link_configs_for_json_output.append(direct_http_config)

    # 保存所有链接到文件
    (INSTALL_DIR / "allnodes.txt").write_text("\n".join(all_links) + "\n")
    (INSTALL_DIR / "jh.txt").write_text("\n".join(all_links) + "\n") 

    # 保存域名到文件
    CUSTOM_DOMAIN_FILE.write_text(domain)

    # 创建LIST_FILE (带颜色) - 这个文件主要用于 status 命令
    list_content_color_file = [] # 使用不同的变量名以避免混淆
    list_content_color_file.append("\033[36m╭───────────────────────────────────────────────────────────────╮\033[0m")
    list_content_color_file.append("\033[36m│                \033[33m✨ ArgoSB 节点信息 ✨                   \033[36m│\033[0m")
    list_content_color_file.append("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    list_content_color_file.append(f"\033[36m│ \033[32m域名 (Domain): \033[0m{domain}")
    list_content_color_file.append(f"\033[36m│ \033[32mUUID: \033[0m{uuid_str}")
    list_content_color_file.append(f"\033[36m│ \033[32m本地Vmess端口 (Local VMess Port): \033[0m{port_vm_ws}")
    list_content_color_file.append(f"\033[36m│ \033[32mWebSocket路径 (WS Path): \033[0m{ws_path_full}")
    list_content_color_file.append("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    list_content_color_file.append("\033[36m│ \033[33m所有节点列表 (All Nodes - 详细信息见 status 或 cat):\033[0m")
    for i, (link, name) in enumerate(zip(all_links, link_names)):
        list_content_color_file.append(f"\033[36m│ \033[32m{i+1}. {name}:\033[0m")
        list_content_color_file.append(f"\033[36m│ \033[0m{link}")
        if i < len(all_links) -1 :
             list_content_color_file.append("\033[36m│ \033[0m") # 在文件内为了可读性，节点间加空行
    list_content_color_file.append("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    list_content_color_file.append("\033[36m│ \033[33m使用方法 (Usage):\033[0m")
    list_content_color_file.append("\033[36m│ \033[32m查看节点: \033[0mpython3 " + os.path.basename(__file__) + " status")
    list_content_color_file.append("\033[36m│ \033[32m单行节点: \033[0mpython3 " + os.path.basename(__file__) + " cat")
    list_content_color_file.append("\033[36m│ \033[32m升级脚本: \033[0mpython3 " + os.path.basename(__file__) + " update")
    list_content_color_file.append("\033[36m│ \033[32m卸载脚本: \033[0mpython3 " + os.path.basename(__file__) + " del")
    list_content_color_file.append("\033[36m╰───────────────────────────────────────────────────────────────╯\033[0m")
    LIST_FILE.write_text("\n".join(list_content_color_file) + "\n")

    # ******** 终端输出部分 ********

    # === 第一部分：带框的信息摘要和带框的节点列表 ===
    print("\033[36m╭───────────────────────────────────────────────────────────────╮\033[0m")
    print("\033[36m│                \033[33m✨ ArgoSB 安装成功! ✨                    \033[36m│\033[0m")
    print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    print(f"\033[36m│ \033[32m域名 (Domain): \033[0m{domain}")
    print(f"\033[36m│ \033[32mUUID: \033[0m{uuid_str}")
    print(f"\033[36m│ \033[32m本地Vmess端口 (Local VMess Port): \033[0m{port_vm_ws}")
    print(f"\033[36m│ \033[32mWebSocket路径 (WS Path): \033[0m{ws_path_full}")
    print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    print("\033[36m│ \033[33m所有节点链接 (带格式):\033[0m") # 标题
    
    # 循环打印所有节点，每个节点带名称和颜色，在框内
    for i, link in enumerate(all_links):
        # 为了美观，可以加上颜色和序号/名称
        print(f"\033[36m│ \033[32m{i+1}. {link_names[i]}:\033[0m") # 带名称
        print(f"\033[36m│ \033[0m{link}")                      # 链接
        if i < len(all_links) - 1: # 如果不是最后一个节点，打印一个框内的空行作为分隔
            print("\033[36m│ \033[0m") 
    
    print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    print(f"\033[36m│ \033[32m详细节点信息及操作指南已保存到: \033[0m{LIST_FILE}")
    print(f"\033[36m│ \033[32m单行节点列表 (纯链接) 已保存到: \033[0m{INSTALL_DIR / 'allnodes.txt'}")
    print("\033[36m│ \033[32m使用 \033[33mpython3 " + os.path.basename(__file__) + " status\033[32m 查看详细状态和节点\033[0m")
    print("\033[36m│ \033[32m使用 \033[33mpython3 " + os.path.basename(__file__) + " cat\033[32m 查看所有单行节点\033[0m")
    print("\033[36m│ \033[32m使用 \033[33mpython3 " + os.path.basename(__file__) + " del\033[32m 删除所有节点\033[0m")
    print("\033[36m╰───────────────────────────────────────────────────────────────╯\033[0m")
    
    # === 第二部分：纯单行节点链接 ===
    print() # 加一个空行，视觉上分隔开两个主要部分
    print("\033[33m以下为所有节点的纯单行链接 (可直接复制):\033[0m")
    print("\033[34m--------------------------------------------------------\033[0m") # 分隔线

    # 逐行打印所有节点链接，不带任何额外修饰
    for link in all_links:
        print(link)
    
    print("\033[34m--------------------------------------------------------\033[0m") # 结束分隔线
    print() # 末尾再加一个空行
    
    write_debug_log(f"链接生成完毕，已保存并按两种格式打印到终端。")
    return True

# 安装过程
def install(args):
    embedded_cloudflare = args.embedded_cloudflare
    if not INSTALL_DIR.exists():
        INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(INSTALL_DIR)
    write_debug_log("开始安装过程")

    # --- 获取配置值 ---
    # UUID
    uuid_str = args.uuid or os.environ.get("UUID") or os.environ.get("uuid")
    if not uuid_str:
        uuid_input = input("请输入自定义UUID (例如: 25bd7521-eed2-45a1-a50a-97e432552aca, 留空则随机生成): ").strip()
        uuid_str = uuid_input or str(uuid.uuid4())
    print(f"使用 UUID: {uuid_str}")
    write_debug_log(f"UUID: {uuid_str}")

    # Vmess Port (vmpt)
    # PORT is reserved by managed web hosts (for example Enzonic).  Prefer
    # the proxy-specific variable and retain PORT as a legacy fallback.
    port_vm_ws_str = str(args.vmpt) if args.vmpt else (
        os.environ.get("SINGBOX_PORT") or os.environ.get("VMPT")
        or os.environ.get("vmpt") or os.environ.get("PORT")
    )
    if not port_vm_ws_str:
        port_vm_ws_str = input(f"请输入自定义Vmess端口 (例如: 49999, 10000-65535, 留空则随机生成): ").strip()
    
    if port_vm_ws_str:
        try:
            port_vm_ws = int(port_vm_ws_str)
            if not (1 <= port_vm_ws <= 65535):
                print("端口号无效，将使用随机端口。")
                port_vm_ws = random.randint(10000, 65535)
        except ValueError:
            print("端口输入非数字，将使用随机端口。")
            port_vm_ws = random.randint(10000, 65535)
    else:
        port_vm_ws = random.randint(10000, 65535)
    print(f"使用 Vmess 本地端口: {port_vm_ws}")
    write_debug_log(f"Vmess Port: {port_vm_ws}")

    # Argo Tunnel Token (agk)
    argo_token = args.agk or os.environ.get("AGK") or os.environ.get("agk")
    if embedded_cloudflare and not (argo_token and argo_token.strip()):
        raise ValueError("AGK is required for --embedded-cloudflare; Quick Tunnel uses standalone cloudflared")
    if not argo_token:
        argo_token_input = input("请输入 Argo Tunnel Token (AGK) (例如: eyJhIjo...Ifs9, 若使用Cloudflare Zero Trust隧道请输入, 留空则使用临时隧道): ").strip()
        argo_token = argo_token_input or None # None if empty
    if argo_token:
        print("使用 Argo Tunnel Token: [redacted]")
        write_debug_log(f"Argo Token: Present (not logged for security)")
    else:
        print("未提供 Argo Tunnel Token，将使用临时隧道 (Quick Tunnel)。")
        write_debug_log("Argo Token: Not provided, using Quick Tunnel.")

    # Custom Domain (agn)
    custom_domain = args.agn or os.environ.get("DOMAIN") or os.environ.get("agn")
    if not custom_domain:
        domain_prompt = "请输入自定义域名 (例如: test.zmkk.fun"
        if argo_token:
            domain_prompt += ", 必须是与Argo Token关联的域名"
        else:
            domain_prompt += ", 或留空以自动获取 trycloudflare.com 域名"
        domain_prompt += "): "
        custom_domain_input = input(domain_prompt).strip()
        custom_domain = custom_domain_input or None

    if custom_domain:
        print(f"使用自定义域名: {custom_domain}")
        write_debug_log(f"Custom Domain (agn): {custom_domain}")
    elif argo_token: # 如果用了token，必须提供域名
        print("\033[31m错误: 使用 Argo Tunnel Token 时必须提供自定义域名 (agn/--domain)。\033[0m")
        sys.exit(1)
    else:
        print("未提供自定义域名，将尝试在隧道启动后自动获取。")
        write_debug_log("Custom Domain (agn): Not provided, will attempt auto-detection.")

    ssh_file = args.ssh_file or os.environ.get("SSH_FILE")
    if ssh_file:
        ssh_file = str(Path(ssh_file).expanduser().resolve())
        if not ssh_file.endswith(".txt"):
            print("错误: --ssh-file 必须指向 .txt 文件。")
            sys.exit(1)
    public_port_value = args.public_port or os.environ.get("PUBLIC_PORT") or port_vm_ws
    try:
        public_port = int(public_port_value)
    except (TypeError, ValueError):
        print("错误: PUBLIC_PORT 必须是整数。")
        sys.exit(1)
    if not (1 <= public_port <= 65535):
        print("错误: public port 必须在 1-65535 范围内。")
        sys.exit(1)
    if ssh_file:
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("127.0.0.1", public_port))
        except OSError as exc:
            print(f"错误: 网关端口 {public_port} 不可用: {exc}")
            sys.exit(1)
        finally:
            probe.close()
    singbox_port = port_vm_ws
    if ssh_file and singbox_port == public_port:
        singbox_port = choose_gateway_upstream_port(public_port)
        print(f"UUID 文件网关使用端口 {public_port}，sing-box 内部端口 {singbox_port}")


    # --- 下载依赖 ---
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = ""
    if system == "linux":
        if "x86_64" in machine or "amd64" in machine: arch = "amd64"
        elif "aarch64" in machine or "arm64" in machine: arch = "arm64"
        elif "armv7" in machine: arch = "arm" # cloudflared uses 'arm' for armv7
        else: arch = "amd64"
    else:
        print(f"不支持的系统类型: {system}")
        sys.exit(1)
    write_debug_log(f"检测到系统: {system}, 架构: {machine}, 使用架构标识: {arch}")

    # sing-box
    singbox_path = INSTALL_DIR / "sing-box"
    fallback_version = "1.14.3" if embedded_cloudflare or os.environ.get("TAILSCALE_AUTH_KEY", "").strip() or os.environ.get("TAILSCALE_STATE_KEY", "").strip() else "1.9.0-beta.11"
    if not singbox_path.exists():
        try:
            print("获取sing-box最新版本号...")
            version_info = http_get("https://api.github.com/repos/SagerNet/sing-box/releases/latest")
            sb_version = json.loads(version_info)["tag_name"].lstrip("v") if version_info else fallback_version
            print(f"sing-box 最新版本: {sb_version}")
        except Exception as e:
            sb_version = fallback_version
            print(f"获取最新版本失败，使用默认版本: {sb_version}，错误: {e}")
        
        sb_name = f"sing-box-{sb_version}-linux-{arch}"
        # Armv7 for sing-box is usually armv7, not just arm
        if arch == "arm": sb_name_actual = f"sing-box-{sb_version}-linux-armv7"
        else: sb_name_actual = sb_name

        sb_url = f"https://github.com/SagerNet/sing-box/releases/download/v{sb_version}/{sb_name_actual}.tar.gz"
        tar_path = INSTALL_DIR / "sing-box.tar.gz"
        
        if not download_file(sb_url, tar_path):
            print("sing-box 下载失败，尝试使用备用地址")
            sb_url_backup = f"https://github.91chi.fun/https://github.com/SagerNet/sing-box/releases/download/v{sb_version}/{sb_name_actual}.tar.gz"
            if not download_file(sb_url_backup, tar_path):
                print("sing-box 备用下载也失败，退出安装")
                sys.exit(1)
        try:
            print("正在解压sing-box...")
            import tarfile
            with tarfile.open(tar_path, "r:gz") as tar:
                tar.extractall(path=INSTALL_DIR)
            
            # shutil.move(INSTALL_DIR / sb_name / "sing-box", singbox_path) # Original path
            # Updated path structure in newer sing-box releases
            extracted_folder_path = INSTALL_DIR / sb_name_actual 
            if not extracted_folder_path.exists(): # sometimes it extracts directly without version in folder name for simpler archs
                 extracted_folder_path = INSTALL_DIR / f"sing-box-{sb_version}-linux-{arch}"


            shutil.move(extracted_folder_path / "sing-box", singbox_path)
            shutil.rmtree(extracted_folder_path)
            tar_path.unlink()
            os.chmod(singbox_path, 0o755)
        except Exception as e:
            print(f"解压或移动sing-box失败: {e}")
            if tar_path.exists(): tar_path.unlink()
            sys.exit(1)

    # cloudflared
    cloudflared_path = INSTALL_DIR / "cloudflared"
    if not embedded_cloudflare and not cloudflared_path.exists():
        cf_arch = arch
        if arch == "armv7": cf_arch = "arm" # cloudflared uses 'arm' for 32-bit arm
        
        cf_url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-{cf_arch}"
        if not download_binary("cloudflared", cf_url, cloudflared_path):
            print("cloudflared 下载失败，尝试使用备用地址")
            cf_url_backup = f"https://github.91chi.fun/https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-{cf_arch}"
            if not download_binary("cloudflared", cf_url_backup, cloudflared_path):
                print("cloudflared 备用下载也失败，退出安装")
                sys.exit(1)

    # --- 配置和启动 ---
    cloudflare = None
    if embedded_cloudflare:
        from tailscale_support import cloudflare_settings
        cloudflare = cloudflare_settings(argo_token)
        # CLI --agk and lowercase agk also feed the anonymous runtime config.
        os.environ["AGK"] = argo_token.strip()
        print(f"Cloudflare: enabling Tunnel in the existing sing-box; origin=http://localhost:{public_port}", flush=True)
    tailscale = None
    if os.environ.get("TAILSCALE_AUTH_KEY", "").strip() or os.environ.get("TAILSCALE_STATE_KEY", "").strip():
        from tailscale_support import settings_from_env
        tailscale = settings_from_env(uuid_str)
        from tailscale_daemon import ensure_binaries
        ensure_binaries(INSTALL_DIR)
        print(f"Tailscale: enabling official tailscaled with SSH, exit node and --advertise-connector; hostname={tailscale['hostname']}, ephemeral={tailscale['ephemeral']}", flush=True)
    # Validate before replacing configuration or stopping an existing service.
    create_sing_box_config(singbox_port, uuid_str, tailscale=tailscale, cloudflare=cloudflare)
    config_data = {
        "uuid_str": uuid_str,
        "port_vm_ws": public_port,
        "singbox_port": singbox_port,
        "gateway_port": public_port if ssh_file else singbox_port,
        "ssh_file": ssh_file,
        "ssh_file_url": (
            f"https://{custom_domain}/{Path(ssh_file).name}"
            if ssh_file and custom_domain else None
        ),
        "argo_token": None,
        "tunnel_token_present": bool(argo_token),
        "cloudflare": cloudflare,
        "tailscale": tailscale,
        "custom_domain_agn": custom_domain, # Will be None if not provided
        "install_date": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config_data, f, indent=2)
    if argo_token and not embedded_cloudflare:
        token_fd = os.open(TUNNEL_TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(token_fd, "w", encoding="utf-8") as token_stream:
            token_stream.write(argo_token)
        TUNNEL_TOKEN_FILE.chmod(0o600)
    elif TUNNEL_TOKEN_FILE.exists():
        TUNNEL_TOKEN_FILE.unlink()
    write_debug_log(f"生成配置文件: {CONFIG_FILE} (tunnel token present: {bool(argo_token)})")

    if ssh_file:
        create_gateway_script(public_port, singbox_port, ssh_file)
    create_startup_script() # Now reads from config for token
    if not args.no_autostart:
        setup_autostart()
    start_services()

    final_domain = custom_domain
    if not argo_token and not custom_domain: # Quick tunnel and no pre-set domain
        print("正在等待临时隧道域名生成...")
        final_domain = get_tunnel_domain()
        if not final_domain:
            print("\033[31m无法获取tunnel域名。请检查argo.log或尝试手动指定域名。\033[0m")
            print("  方法1: python3 " + os.path.basename(__file__) + " --agn your-domain.com")
            print("  方法2: export agn=your-domain.com && python3 " + os.path.basename(__file__))
            sys.exit(1)
    elif argo_token and not custom_domain: # Should have exited earlier, but as a safeguard
        print("\033[31m错误: 使用Argo Token时，自定义域名是必需的但未提供。\033[0m")
        sys.exit(1)
    
    if final_domain:
        if ssh_file:
            config_data["ssh_file_url"] = f"https://{final_domain}/{Path(ssh_file).name}"
            CONFIG_FILE.write_text(json.dumps(config_data, indent=2))
            print(f"SSH 会话文件预期地址: {config_data['ssh_file_url']}")
        generate_links(final_domain, public_port, uuid_str)
    else: # This case should ideally not be reached if logic above is correct
        print("\033[31m最终域名未能确定，无法生成链接。\033[0m")
        sys.exit(1)


# 设置开机自启动
def setup_autostart():
    try:
        crontab_list = subprocess.check_output("crontab -l 2>/dev/null || echo ''", shell=True, text=True)
        lines = crontab_list.splitlines()
        
        script_name_sb = (INSTALL_DIR / "start_sb.sh").resolve()
        script_name_cf = (INSTALL_DIR / "start_cf.sh").resolve()
        script_name_gateway = (INSTALL_DIR / "start_gateway.sh").resolve()

        filtered_lines = [
            line for line in lines 
            if str(script_name_sb) not in line and str(script_name_cf) not in line and str(script_name_gateway) not in line and line.strip()
        ]
        
        filtered_lines = [line for line in filtered_lines if str((INSTALL_DIR / "start_tailscale.sh").resolve()) not in line]
        filtered_lines.append(f"@reboot {script_name_sb} >/dev/null 2>&1")
        if (INSTALL_DIR / "start_tailscale.sh").exists():
            filtered_lines.append(f"@reboot {(INSTALL_DIR / 'start_tailscale.sh').resolve()} >/dev/null 2>&1")
        if (INSTALL_DIR / "start_gateway.sh").exists():
            filtered_lines.append(f"@reboot {script_name_gateway} >/dev/null 2>&1")
        if (INSTALL_DIR / "start_cf.sh").exists():
            filtered_lines.append(f"@reboot {script_name_cf} >/dev/null 2>&1")
        
        new_crontab = "\n".join(filtered_lines).strip() + "\n"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp_crontab_file:
            tmp_crontab_file.write(new_crontab)
            crontab_file_path = tmp_crontab_file.name
        
        subprocess.run(f"crontab {crontab_file_path}", shell=True, check=True)
        os.unlink(crontab_file_path)
            
        write_debug_log("已设置开机自启动")
        print("开机自启动设置成功。")
    except Exception as e:
        write_debug_log(f"设置开机自启动失败: {e}")
        print(f"设置开机自启动失败: {e}。但不影响正常使用。")

# 卸载脚本
def uninstall():
    stop_tailscale_services()
    print("开始卸载服务...")
    
    # 停止服务
    for pid_file_path in [SB_PID_FILE, GATEWAY_PID_FILE, ARGO_PID_FILE]:
        if pid_file_path.exists():
            try:
                pid = pid_file_path.read_text().strip()
                if pid:
                    print(f"正在停止进程 PID: {pid} (来自 {pid_file_path.name})")
                    os.system(f"kill {pid} 2>/dev/null || true")
            except Exception as e:
                print(f"停止进程时出错 ({pid_file_path.name}): {e}")
    time.sleep(1) # 给进程一点时间退出

    # 强制停止 (如果还在运行)
    print("尝试强制终止可能残留的 sing-box 和 cloudflared 进程...")
    os.system("pkill -9 -f 'sing-box run -c sb.json' 2>/dev/null || true")
    os.system(f"pkill -9 -f {shlex.quote(str(GATEWAY_SCRIPT_FILE))} 2>/dev/null || true")
    os.system("pkill -9 -f 'cloudflared tunnel --url' 2>/dev/null || true") # Quick Tunnel
    os.system("pkill -9 -f 'cloudflared tunnel --no-autoupdate run' 2>/dev/null || true") # Named Tunnel

    # 移除crontab项
    try:
        crontab_list = subprocess.check_output("crontab -l 2>/dev/null || echo ''", shell=True, text=True)
        lines = crontab_list.splitlines()
        
        script_name_sb_str = str((INSTALL_DIR / "start_sb.sh").resolve())
        script_name_cf_str = str((INSTALL_DIR / "start_cf.sh").resolve())
        script_name_gateway_str = str((INSTALL_DIR / "start_gateway.sh").resolve())

        filtered_lines = [
            line for line in lines
            if script_name_sb_str not in line and script_name_cf_str not in line and script_name_gateway_str not in line and line.strip()
        ]
        
        filtered_lines = [line for line in filtered_lines if str((INSTALL_DIR / "start_tailscale.sh").resolve()) not in line]
        new_crontab = "\n".join(filtered_lines).strip()
        
        if not new_crontab: # 如果清空了所有条目
            subprocess.run("crontab -r", shell=True, check=False) # check=False as it might error if no crontab exists
            print("Crontab 清空 (或原有条目已移除)。")
        else:
            with tempfile.NamedTemporaryFile(mode='w', delete=False) as tmp_crontab_file:
                tmp_crontab_file.write(new_crontab + "\n")
                crontab_file_path = tmp_crontab_file.name
            subprocess.run(f"crontab {crontab_file_path}", shell=True, check=True)
            os.unlink(crontab_file_path)
            print("Crontab 自启动项已移除。")
    except Exception as e:
        print(f"移除crontab项时出错: {e}")

    # 删除安装目录
    if INSTALL_DIR.exists():
        try:
            shutil.rmtree(INSTALL_DIR)
            print(f"安装目录 {INSTALL_DIR} 已删除。")
        except Exception as e:
            print(f"无法完全删除安装目录 {INSTALL_DIR}: {e}。请手动删除。")
            
    print("卸载完成。")
    sys.exit(0)

# 升级脚本
def upgrade():
    script_url = "https://raw.githubusercontent.com/yonggekkk/argosb/main/agsb_custom_domain.py" # 假设这是最新脚本的地址
    print(f"正在从 {script_url} 下载最新脚本...")
    try:
        script_content = http_get(script_url)
        if script_content:
            script_path = Path(__file__).resolve()
            backup_path = script_path.with_suffix(script_path.suffix + ".bak")
            shutil.copyfile(script_path, backup_path) #备份旧脚本
            print(f"旧脚本已备份到: {backup_path}")
            
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(script_content)
            os.chmod(script_path, 0o755)
            print("\033[32m脚本升级完成！请重新运行脚本。\033[0m")
        else:
            print("\033[31m升级失败，无法下载最新脚本。\033[0m")
    except Exception as e:
        print(f"\033[31m升级过程中出错: {e}\033[0m")
    sys.exit(0)

# 检查脚本运行状态
def check_status():
    sb_running = process_running(SB_PID_FILE)
    cf_running = process_running(ARGO_PID_FILE)
    embedded_cloudflare = False
    gateway_required = False
    gateway_running = True
    tailscale_running = True
    if CONFIG_FILE.exists():
        try:
            config = json.loads(CONFIG_FILE.read_text())
            embedded_cloudflare = bool(config.get("cloudflare"))
            if embedded_cloudflare:
                cf_running = sb_running
            if config.get("tailscale"):
                tailscale_running = process_running(INSTALL_DIR / "tailscaled.pid") and process_running(INSTALL_DIR / "tailscale-launcher.pid") and (INSTALL_DIR / "tailscale-ready.json").exists()
            gateway_required = bool(config.get("ssh_file"))
            gateway_running = process_running(GATEWAY_PID_FILE)
        except (OSError, ValueError, json.JSONDecodeError):
            gateway_running = False

    if sb_running and cf_running and tailscale_running and (not gateway_required or gateway_running) and LIST_FILE.exists():
        print("\033[36m╭───────────────────────────────────────────────────────────────╮\033[0m")
        print("\033[36m│                \033[33m✨ ArgoSB 运行状态 ✨                    \033[36m│\033[0m")
        print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
        service = "sing-box（内置 Cloudflare Tunnel，连接状态见 sb.log）" if embedded_cloudflare else "sing-box & cloudflared"
        print(f"\033[36m│ \033[32m服务进程: \033[33m正在运行 ({service})\033[0m")
        
        domain_to_display = "未知"
        if CUSTOM_DOMAIN_FILE.exists():
            domain_to_display = CUSTOM_DOMAIN_FILE.read_text().strip()
            print(f"\033[36m│ \033[32m当前使用域名: \033[0m{domain_to_display}")
        elif CONFIG_FILE.exists(): # Fallback to config if custom_domain.txt not there
            config = json.loads(CONFIG_FILE.read_text())
            if config.get("custom_domain_agn"):
                 domain_to_display = config["custom_domain_agn"]
                 print(f"\033[36m│ \033[32m配置域名 (agn): \033[0m{domain_to_display}")
            elif not config.get("tunnel_token_present", config.get("argo_token")) and LOG_FILE.exists(): # Quick tunnel, try log
                log_content = LOG_FILE.read_text()
                match = re.search(r'https://([a-zA-Z0-9.-]+\.trycloudflare\.com)', log_content)
                if match:
                    domain_to_display = match.group(1)
                    print(f"\033[36m│ \033[32mArgo临时域名: \033[0m{domain_to_display}")
        
        if domain_to_display == "未知":
             print("\033[36m│ \033[31m域名信息未找到或未生成，请检查配置或日志。\033[0m")

        print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
        if (INSTALL_DIR / "allnodes.txt").exists():
            print("\033[36m│ \033[33m节点链接 (部分示例):\033[0m")
            with open(INSTALL_DIR / "allnodes.txt", 'r') as f:
                links = f.read().splitlines()
                for i in range(min(3, len(links))):
                    print(f"\033[36m│ \033[0m{links[i][:70]}...") # 打印部分链接
            if len(links) > 3:
                print("\033[36m│ \033[32m... 更多节点请使用 'cat' 命令查看 ...\033[0m")
        print("\033[36m╰───────────────────────────────────────────────────────────────╯\033[0m")
        return True
    
    status_msgs = []
    if not tailscale_running: status_msgs.append("Tailscale 未运行或未就绪")
    if not sb_running: status_msgs.append("sing-box 未运行")
    if gateway_required and not gateway_running: status_msgs.append("UUID 文件网关未运行")
    if not cf_running and not embedded_cloudflare: status_msgs.append("cloudflared 未运行")
    if not LIST_FILE.exists(): status_msgs.append("节点信息文件未生成")

    print("\033[36m╭───────────────────────────────────────────────────────────────╮\033[0m")
    print("\033[36m│                \033[33m✨ ArgoSB 运行状态 ✨                    \033[36m│\033[0m")
    print("\033[36m├───────────────────────────────────────────────────────────────┤\033[0m")
    if status_msgs:
        print("\033[36m│ \033[31mArgoSB 服务异常:\033[0m")
        for msg in status_msgs:
            print(f"\033[36m│   - {msg}\033[0m")
        print("\033[36m│ \033[32m尝试重新安装或检查日志: \033[33mpython3 " + os.path.basename(__file__) + " install\033[0m")
    else: # Should be caught by first if, but as a fallback
         print("\033[36m│ \033[31mArgoSB 未运行或配置不完整。\033[0m")
         print("\033[36m│ \033[32m运行 \033[33mpython3 " + os.path.basename(__file__) + "\033[32m 开始安装。\033[0m")
    print("\033[36m╰───────────────────────────────────────────────────────────────╯\033[0m")
    return False


# 创建sing-box配置
def create_sing_box_config(port_vm_ws, uuid_str, tailscale=None, cloudflare=None):
    write_debug_log(f"创建sing-box配置，端口: {port_vm_ws}, UUID: {uuid_str}")
    ws_path = f"/{uuid_str[:8]}-vm" # 和 generate_links 中的路径保持一致

    config_dict = {
        "log": {"level": "info", "timestamp": True},
        "inbounds": [{
            "type": "vmess", "tag": "vmess-in", "listen": "127.0.0.1",
            "listen_port": port_vm_ws, "tcp_fast_open": True, 
            "proxy_protocol": False, # No proxy protocol from local cloudflared
            "users": [{"uuid": uuid_str, "alterId": 0}], # alterId 0 is common now
            "transport": {
                "type": "ws", "path": ws_path,
                "max_early_data": 2048, "early_data_header_name": "Sec-WebSocket-Protocol"
            }
        }],
        "outbounds": [{"type": "direct", "tag": "direct"}]
    }
    sb_config_file = INSTALL_DIR / "sb.json"
    if tailscale and int(port_vm_ws) == 22:
        raise ValueError("PORT=22 conflicts with Tailscale SSH; choose another VMess port")
    if cloudflare:
        from tailscale_support import add_cloudflare, validate_config
        add_cloudflare(config_dict)
        validate_config(INSTALL_DIR / "sing-box", config_dict)
    with open(sb_config_file, 'w') as f:
        json.dump(config_dict, f, indent=2)
    write_debug_log(f"sing-box配置已写入文件: {sb_config_file}")
    return True

# 创建文件/WebSocket网关。Cloudflare只需要一个 origin 端口：
# UUID.txt 由网关直接返回，其他请求（包括 sing-box 的 WebSocket 握手）转发到内部端口。
def create_gateway_script(public_port, singbox_port, ssh_file):
    if not ssh_file:
        return None
    ssh_path = Path(ssh_file).expanduser().resolve()
    file_name = ssh_path.name
    if not file_name.endswith(".txt"):
        raise ValueError("--ssh-file 必须是 .txt 文件")

    gateway_source = textwrap.dedent("""\
        #!/usr/bin/env python3
        import select
        import socket
        import threading
        from pathlib import Path
        from urllib.parse import urlsplit

        LISTEN_HOST = "127.0.0.1"
        PUBLIC_PORT = __PUBLIC_PORT__
        UPSTREAM_PORT = __UPSTREAM_PORT__
        FILE_NAME = __FILE_NAME__
        FILE_PATH = Path(__FILE_PATH__)
        MAX_HEADER_SIZE = 65536

        def read_request(client):
            data = bytearray()
            while b"\\r\\n\\r\\n" not in data and len(data) < MAX_HEADER_SIZE:
                chunk = client.recv(8192)
                if not chunk:
                    break
                data.extend(chunk)
            return bytes(data)

        def send_file(client, method):
            try:
                body = FILE_PATH.read_bytes()
            except OSError:
                body = b"SSH session file is not ready\\n"
                status = b"503 Service Unavailable"
            else:
                status = b"200 OK"
            headers = (
                b"HTTP/1.1 " + status + b"\\r\\n"
                b"Content-Type: text/plain; charset=utf-8\\r\\n"
                + b"Content-Length: " + str(len(body)).encode("ascii") + b"\\r\\n"
                b"Cache-Control: no-store\\r\\nConnection: close\\r\\n\\r\\n"
            )
            client.sendall(headers)
            if method != "HEAD":
                client.sendall(body)

        def relay(client, request):
            upstream = socket.create_connection((LISTEN_HOST, UPSTREAM_PORT), timeout=10)
            try:
                upstream.settimeout(None)
                upstream.sendall(request)
                sockets = [client, upstream]
                while sockets:
                    readable, _, _ = select.select(sockets, [], [])
                    for source in readable:
                        target = upstream if source is client else client
                        chunk = source.recv(65536)
                        if not chunk:
                            sockets.remove(source)
                            try:
                                target.shutdown(socket.SHUT_WR)
                            except OSError:
                                pass
                            continue
                        target.sendall(chunk)
            finally:
                upstream.close()

        def handle(client):
            try:
                request = read_request(client)
                if not request:
                    return
                first_line = request.split(b"\\r\\n", 1)[0].decode("latin1")
                parts = first_line.split(" ", 2)
                if len(parts) != 3:
                    return
                method, target, _ = parts
                path = urlsplit(target).path
                if path == "/" + FILE_NAME and method in ("GET", "HEAD"):
                    send_file(client, method)
                else:
                    relay(client, request)
            except (OSError, ValueError):
                pass
            finally:
                client.close()

        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((LISTEN_HOST, PUBLIC_PORT))
        listener.listen(128)
        while True:
            client, _ = listener.accept()
            threading.Thread(target=handle, args=(client,), daemon=True).start()
    """)
    gateway_source = gateway_source.replace("__PUBLIC_PORT__", str(public_port))
    gateway_source = gateway_source.replace("__UPSTREAM_PORT__", str(singbox_port))
    gateway_source = gateway_source.replace("__FILE_NAME__", repr(file_name))
    gateway_source = gateway_source.replace("__FILE_PATH__", repr(str(ssh_path)))
    GATEWAY_SCRIPT_FILE.write_text(gateway_source, encoding="utf-8")
    GATEWAY_SCRIPT_FILE.chmod(0o755)
    return GATEWAY_SCRIPT_FILE


# 创建启动脚本
def create_startup_script():
    if not CONFIG_FILE.exists():
        print("配置文件 config.json 不存在，无法创建启动脚本。请先执行安装。")
        return

    config = json.loads(CONFIG_FILE.read_text())
    public_port = int(config["port_vm_ws"])
    singbox_port = int(config.get("singbox_port", public_port))
    gateway_port = int(config.get("gateway_port", singbox_port))
    ssh_file = config.get("ssh_file")
    argo_token = TUNNEL_TOKEN_FILE.exists() or bool(config.get("argo_token"))
    install_dir = shlex.quote(str(INSTALL_DIR.resolve()))

    sb_command = "./sing-box run -c sb.json"
    if config.get("tailscale") or config.get("cloudflare"):
        import tailscale_support
        helper_path = INSTALL_DIR / "tailscale_support.py"
        source_path = Path(tailscale_support.__file__).resolve()
        if source_path != helper_path.resolve():
            shutil.copyfile(source_path, helper_path)
        import tailscale_state
        state_helper = INSTALL_DIR / "tailscale_state.py"
        state_source = Path(tailscale_state.__file__).resolve()
        if state_source != state_helper.resolve():
            shutil.copyfile(state_source, state_helper)
        snapshot_target = INSTALL_DIR / "tailscale-state.enc"
        if (config.get("tailscale") or {}).get("state_snapshot"):
            if tailscale_state.SNAPSHOT_PATH.resolve() != snapshot_target.resolve():
                shutil.copyfile(tailscale_state.SNAPSHOT_PATH, snapshot_target)
            snapshot_target.chmod(0o600)
        else:
            snapshot_target.unlink(missing_ok=True)
        sb_command = f"{shlex.quote(sys.executable)} {shlex.quote(str(helper_path.resolve()))} {install_dir}"

    tailscale_script = INSTALL_DIR / "start_tailscale.sh"
    if config.get("tailscale"):
        import tailscale_daemon
        manager = INSTALL_DIR / "tailscale_daemon.py"
        source = Path(tailscale_daemon.__file__).resolve()
        if source != manager.resolve():
            shutil.copyfile(source, manager)
        tailscale_script.write_text(f"#!/bin/bash\ncd {install_dir}\n"
            f"{shlex.quote(sys.executable)} {shlex.quote(str(manager.resolve()))} {install_dir} > tailscale.log 2>&1 &\n"
            "echo $! > tailscale-launcher.pid\n")
        tailscale_script.chmod(0o755)
    else:
        tailscale_script.unlink(missing_ok=True)

    sb_start_script_path = INSTALL_DIR / "start_sb.sh"
    sb_start_content = f'''#!/bin/bash
cd {install_dir}
{sb_command} > sb.log 2>&1 &
echo $! > {shlex.quote(SB_PID_FILE.name)}
'''
    sb_start_script_path.write_text(sb_start_content)
    os.chmod(sb_start_script_path, 0o755)

    gateway_start_script_path = INSTALL_DIR / "start_gateway.sh"
    if ssh_file and GATEWAY_SCRIPT_FILE.exists():
        gateway_start_content = f'''#!/bin/bash
cd {install_dir}
{shlex.quote(sys.executable)} {shlex.quote(str(GATEWAY_SCRIPT_FILE))} > gateway.log 2>&1 &
echo $! > {shlex.quote(GATEWAY_PID_FILE.name)}
'''
        gateway_start_script_path.write_text(gateway_start_content)
        os.chmod(gateway_start_script_path, 0o755)
    elif gateway_start_script_path.exists():
        gateway_start_script_path.unlink()

    cf_start_script_path = INSTALL_DIR / "start_cf.sh"
    if config.get("cloudflare"):
        # Replace any launcher from the previous standalone installation.
        cf_start_script_path.unlink(missing_ok=True)
        write_debug_log("启动脚本已创建: Cloudflare Tunnel 使用 sing-box 内置入站")
        return
    cf_cmd_base = "./cloudflared tunnel --no-autoupdate"
    origin_url = f"http://127.0.0.1:{gateway_port}"
    if argo_token:
        # Named tunnels read their hostname from the Cloudflare tunnel config;
        # the local gateway is the single origin on gateway_port.
        if TUNNEL_TOKEN_FILE.exists():
            cf_cmd = f"{cf_cmd_base} run --token-file {shlex.quote(str(TUNNEL_TOKEN_FILE))}"
        else:
            cf_cmd = f"{cf_cmd_base} run --token {shlex.quote(str(config['argo_token']))}"
    else:
        cf_cmd = f"{cf_cmd_base} --url {origin_url} --edge-ip-version auto --protocol http2"
    cf_start_content = f'''#!/bin/bash
cd {install_dir}
{cf_cmd} > {shlex.quote(LOG_FILE.name)} 2>&1 &
echo $! > {shlex.quote(ARGO_PID_FILE.name)}
'''
    cf_start_script_path.write_text(cf_start_content)
    os.chmod(cf_start_script_path, 0o755)
    write_debug_log(
        f"启动脚本已创建: public_port={public_port}, singbox_port={singbox_port}, "
        f"gateway_port={gateway_port}, ssh_file={ssh_file}"
    )

# Stop only processes owned by this installation before replacing them.
def stop_managed_service(pid_file, binary, script=None):
    try:
        pid = int(pid_file.read_text().strip())
        executable = Path(f"/proc/{pid}/exe").resolve()
        # Atomic upgrades leave the running executable marked as deleted.
        if Path(str(executable).removesuffix(" (deleted)")) != binary.resolve():
            return
        if script is not None and str(script.resolve()).encode() not in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0"):
            return
        os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if not Path(f"/proc/{pid}/exe").exists():
                break
            time.sleep(0.1)
        else:
            if Path(f"/proc/{pid}/exe").resolve() == executable:
                os.kill(pid, signal.SIGKILL)
    except (OSError, ValueError):
        return


def stop_tailscale_services():
    stop_managed_service(INSTALL_DIR / "tailscale-launcher.pid", Path(sys.executable), INSTALL_DIR / "tailscale_daemon.py")
    stop_managed_service(INSTALL_DIR / "tailscaled.pid", INSTALL_DIR / "bin" / "tailscaled")
    stop_managed_service(INSTALL_DIR / "tailscaled.pid", INSTALL_DIR / "tailscaled")
    for name in ("tailscale-launcher.pid", "tailscaled.pid", "tailscale-ready.json"):
        (INSTALL_DIR / name).unlink(missing_ok=True)


def process_running(pid_file):
    try:
        pid = int(pid_file.read_text().strip())
        if pid <= 0 or not Path(f"/proc/{pid}/exe").exists():
            return False
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def service_pid_files(config):
    services = [("sing-box", SB_PID_FILE)]
    if not config.get("cloudflare"):
        services.append(("cloudflared", ARGO_PID_FILE))
    if config.get("ssh_file"):
        services.append(("UUID 文件网关", GATEWAY_PID_FILE))
    if config.get("tailscale"):
        services.append(("Tailscale launcher", INSTALL_DIR / "tailscale-launcher.pid"))
    return services


# 启动服务
def start_services():
    config = json.loads(CONFIG_FILE.read_text())
    embedded_cloudflare = bool(config.get("cloudflare"))
    if config.get("tailscale") or (INSTALL_DIR / "tailscale-launcher.pid").exists() or (INSTALL_DIR / "tailscaled.pid").exists():
        stop_tailscale_services()
    stop_managed_service(SB_PID_FILE, INSTALL_DIR / "sing-box")
    stop_managed_service(ARGO_PID_FILE, INSTALL_DIR / "cloudflared")
    if embedded_cloudflare:
        ARGO_PID_FILE.unlink(missing_ok=True)
    print("正在启动sing-box服务...")
    subprocess.run(["bash", str(INSTALL_DIR / "start_sb.sh")], check=True)
    if config.get("tailscale"):
        print("Tailscale: starting independent userspace daemon; diagnostics are in tailscale.log", flush=True)
        subprocess.run(["bash", str(INSTALL_DIR / "start_tailscale.sh")], check=True)
    gateway_script = INSTALL_DIR / "start_gateway.sh"
    if gateway_script.exists():
        print("正在启动 UUID 文件网关...")
        subprocess.run(["bash", str(gateway_script)], check=True)

    if embedded_cloudflare:
        print("Cloudflare: waiting for sing-box startup (up to 120 seconds); edge registration is reported in sb.log", flush=True)
    else:
        print("正在启动cloudflared服务...")
        subprocess.run(["bash", str(INSTALL_DIR / "start_cf.sh")], check=True)
        print("等待服务启动 (约5秒)...")
        time.sleep(5)

    # Embedded Cloudflare may wait for four edge registrations before sing-box
    # finishes startup. Keep forwarding its logs while waiting for the listener.
    deadline = time.monotonic() + (120 if embedded_cloudflare or config.get("tailscale") else 0)
    next_progress = time.monotonic() + 15
    ports = {int(config.get("singbox_port", config["port_vm_ws"])), int(config["gateway_port"])}
    while True:
        for label, pid_file in service_pid_files(config):
            if not process_running(pid_file):
                raise RuntimeError(f"{label} 启动失败；请检查 {INSTALL_DIR} 下的日志")
        pending = []
        for port in ports:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.settimeout(1)
                if probe.connect_ex(("127.0.0.1", port)) != 0:
                    pending.append(port)
        tailscale_ready = (not config.get("tailscale") or (
            (INSTALL_DIR / "tailscale-ready.json").exists() and process_running(INSTALL_DIR / "tailscaled.pid")))
        if not pending and tailscale_ready:
            break
        if time.monotonic() >= deadline:
            raise RuntimeError(f"服务尚未就绪：本地端口={pending}, Tailscale ready={tailscale_ready}；请检查 {INSTALL_DIR} 下的日志")
        if time.monotonic() >= next_progress:
            if pending:
                print("Cloudflare: sing-box is still starting; check edge connection diagnostics above", flush=True)
            if not tailscale_ready:
                print("Tailscale: waiting for node login/configuration; check tailscale.log", flush=True)
            next_progress = time.monotonic() + 15
        time.sleep(0.5)
    if embedded_cloudflare:
        print("Cloudflare: sing-box process and local listener are running; check inbound/cloudflared logs for tunnel connectivity", flush=True)
    write_debug_log("服务启动命令已执行。")

# 获取tunnel域名 (仅用于Quick Tunnel)
def get_tunnel_domain():
    retry_count = 0
    max_retries = 15 # 增加重试次数
    while retry_count < max_retries:
        if LOG_FILE.exists():
            try:
                log_content = LOG_FILE.read_text()
                match = re.search(r'https://([a-zA-Z0-9.-]+\.trycloudflare\.com)', log_content)
                if match:
                    domain = match.group(1)
                    write_debug_log(f"从日志中提取到临时域名: {domain}")
                    print(f"获取到临时域名: {domain}")
                    return domain
            except Exception as e:
                write_debug_log(f"读取或解析日志文件 {LOG_FILE} 出错: {e}")
        
        retry_count += 1
        print(f"等待tunnel域名生成... (尝试 {retry_count}/{max_retries}, 检查 {LOG_FILE})")
        time.sleep(3) # 每次等待3秒
    
    write_debug_log("获取tunnel域名超时。")
    return None

# 主函数
def main():
    print_info()
    args = parse_args()

    if args.action == "install":
        install(args)
    elif args.action in ["uninstall", "del"]:
        uninstall()
    elif args.action == "update":
        upgrade()
    elif args.action == "status":
        check_status()
    elif args.action == "cat":
        all_nodes_path = INSTALL_DIR / "allnodes.txt"
        if all_nodes_path.exists():
            print(all_nodes_path.read_text().strip())
        else:
            print(f"\033[31m节点文件 {all_nodes_path} 未找到。请先安装或运行 status。\033[0m")
    else: # 默认行为，通常是 'install' 或者检查后提示
        if INSTALL_DIR.exists() and CONFIG_FILE.exists() and SB_PID_FILE.exists():
            print("\033[33m检测到ArgoSB可能已安装并正在运行。\033[0m")
            if check_status():
                 print("\033[32m如需重新安装，请先执行卸载: python3 " + os.path.basename(__file__) + " del\033[0m")
            else:
                print("\033[31m服务状态异常，建议尝试重新安装。\033[0m")
                install(args) # 尝试重新安装
        else:
            print("\033[33m未检测到完整安装，开始执行安装流程...\033[0m")
            install(args)

if __name__ == "__main__":
    script_name = os.path.basename(__file__)
    if len(sys.argv) == 1: # 如果只运行脚本名，没有其他参数
        # 检查是否已安装，如果已安装且在运行，显示status，否则进行安装
        if INSTALL_DIR.exists() and CONFIG_FILE.exists() and SB_PID_FILE.exists():
            print(f"\033[33m检测到 ArgoSB 可能已安装。显示当前状态。\033[0m")
            print(f"\033[33m如需重新安装，请运行: python3 {script_name} install\033[0m")
            print(f"\033[33m如需卸载，请运行: python3 {script_name} del\033[0m")
            check_status()
        else:
            print(f"\033[33m未检测到安装或运行中的服务，将引导进行安装。\033[0m")
            print(f"\033[33m你可以通过 'python3 {script_name} --help' 查看所有选项。\033[0m")
            args = parse_args() # 解析空参数，会得到默认的 "install" action
            install(args) # 调用安装函数
    else:
        main()
