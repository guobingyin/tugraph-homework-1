#!/usr/bin/env bash
# 启动 TuGraph 4.5.0（Mini Runtime）容器。
# 7070: TuGraph Browser HTTP；7687: Bolt；9090: REST/RPC。
# 仅绑定 ECS 的 127.0.0.1，不向公网暴露数据库端口；本地通过 SSH 端口转发访问。
set -euo pipefail

mkdir -p /root/tugraph/data /root/tugraph/log
docker rm -f tugraph_demo >/dev/null 2>&1 || true
docker run -d --name tugraph_demo --restart unless-stopped \
  -p 127.0.0.1:7070:7070 \
  -p 127.0.0.1:7687:7687 \
  -p 127.0.0.1:9090:9090 \
  -v /root/tugraph/data:/var/lib/lgraph/data \
  -v /root/tugraph/log:/var/log/lgraph_log \
  reg.docker.alibaba-inc.com/fma/tugraph-mini-runtime-centos7:4.5.0

sleep 5
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
curl -sS -o /dev/null -w 'TuGraph Browser HTTP status: %{http_code}\n' http://127.0.0.1:7070/
