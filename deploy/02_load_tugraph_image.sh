#!/usr/bin/env bash
# 在阿里云 ECS 上执行：从 TuGraph 官方 OSS 下载 4.5.0 mini runtime 镜像并导入 Docker。
# 文件大小：1,415,354,368 字节
# SHA-256：ce43c2724dab96f367e4b0d7334a01241c478764339c4f4c528e0433517741cb
set -euo pipefail

URL="https://tugraph-web.oss-cn-beijing.aliyuncs.com/tugraph/tugraph-4.5.0/tugraph-mini-runtime-centos7-4.5.0.tar"
FILE="/root/tugraph-mini-runtime-centos7-4.5.0.tar"

curl -fL --retry 5 --retry-delay 3 -o "$FILE" "$URL"
sha256sum "$FILE"
docker load -i "$FILE"
docker images --filter reference='*tugraph*'
