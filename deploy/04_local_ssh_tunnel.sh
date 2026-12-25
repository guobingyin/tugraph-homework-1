#!/usr/bin/env bash
# 在本地管理机执行（示例）：把 ECS 上只监听 127.0.0.1 的 TuGraph 端口映射到本机。
# 请把 <ECS_USER>、<ECS_HOST>、<SSH_KEY> 替换为实际值；不要把真实私钥或服务器 IP 提交到仓库。
#
# 本作业实际使用的本地映射：
#   本机 17070 -> ECS 7070 (TuGraph Browser HTTP)
#   本机 17687 -> ECS 7687 (Bolt)
#   本机 19090 -> ECS 9090 (REST/RPC)
# 启动后，浏览器访问 http://127.0.0.1:17070/，登录页的数据库地址填 127.0.0.1:17687。
set -euo pipefail

ssh -N \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -i "${SSH_KEY:?set SSH_KEY first}" \
  -L 127.0.0.1:17070:127.0.0.1:7070 \
  -L 127.0.0.1:17687:127.0.0.1:7687 \
  -L 127.0.0.1:19090:127.0.0.1:9090 \
  "${ECS_USER:-root}@${ECS_HOST:?set ECS_HOST first}"
