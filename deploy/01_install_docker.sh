#!/usr/bin/env bash
# 作业 1：阿里云 ECS（Ubuntu 22.04.5 LTS）安装 Docker Engine。
# 说明：实际部署时 Docker 官方源的大包下载较慢，因此改用 Ubuntu 22.04
# 自带的 docker.io 软件包（由阿里云内网 Ubuntu 镜像源提供，版本 29.1.3）。
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y docker.io
systemctl enable --now docker
docker --version
systemctl is-active docker
