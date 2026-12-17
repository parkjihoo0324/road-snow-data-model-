#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
project="$(pwd -P)"
run_user="$(id -un)"
camera="${1:-usb}"
port="${2:-auto}"
if [ "$(id -u)" -eq 0 ]; then
  echo "sudo 없이 bash install_service.sh 로 실행하세요." >&2
  exit 1
fi
case "$project" in *[!a-zA-Z0-9_./-]*) echo "공백 없는 폴더 경로에 프로젝트를 두세요." >&2; exit 1;; esac
case "$camera" in usb|csi) ;; *) echo "카메라는 usb 또는 csi입니다." >&2; exit 1;; esac
case "$port" in *[!a-zA-Z0-9_./:-]*) echo "포트 경로에 허용되지 않는 문자가 있습니다." >&2; exit 1;; esac
if [ ! -x "$project/.venv/bin/python" ]; then
  echo "먼저 bash setup_pi.sh 를 실행하세요." >&2
  exit 1
fi
sudo tee /etc/systemd/system/road-snow.service > /dev/null <<EOF
[Unit]
Description=Road snow camera and Arduino USB sender
After=systemd-udevd.service
StartLimitIntervalSec=0

[Service]
Type=simple
User=$run_user
WorkingDirectory=$project
ExecStart=$project/.venv/bin/python $project/main.py --camera $camera --port $port
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now road-snow.service
echo "부팅 자동 시작을 설정했습니다."
