#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
sudo apt update
sudo apt install -y python3-venv python3-numpy python3-pil python3-serial python3-opencv
if [ "${1:-usb}" = "csi" ]; then
  sudo apt install -y python3-picamera2
fi
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install ai-edge-litert
echo "설치 완료. 자동 시작은 bash install_service.sh 로 설정하세요."
