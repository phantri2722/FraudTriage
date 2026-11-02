#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 curl python3-venv
systemctl enable --now docker
mkdir -p /opt/fraudtriage
