# 최신 라즈베리 파이 도로 눈 인식 프로그램

Raspberry Pi 4가 카메라 사진에서 도로 주행면의 눈과 슬러시를 판별하고, USB로 연결한 아두이노에 결과를 보냅니다. 이미 학습된 MobileNetV2 기반 TFLite 모델을 사용합니다.

## 구성

| 파일 | 역할 |
|---|---|
| `main.py` | USB 포트 검색, 판정 안정화, 전송과 재연결 |
| `vision.py` | 카메라 입력과 모델 추론 |
| `road_snow.tflite`, `labels.txt` | 학습된 모델과 출력 라벨 |
| `arduino_receiver/arduino_receiver.ino` | 아두이노 수신 및 내장 LED 표시 |
| `setup_pi.sh` | Pi에 필요한 프로그램 설치 |
| `run.sh` | 수동 실행 |
| `install_service.sh` | Pi 부팅 시 자동 실행 설정 |

학습용 사진 폴더는 추론에 필요하지 않습니다. 모델을 다시 학습할 때 별도로 사용합니다.

## 1. 아두이노 준비

1. PC에서 Arduino IDE를 설치하고 `arduino_receiver/arduino_receiver.ino`를 엽니다.
2. 보드에 적힌 모델을 확인해 **도구 → 보드**, **도구 → 포트**를 선택하고 업로드합니다. 모델을 모르면 보드 앞뒤의 글자를 확인하세요.
3. 업로드가 끝나면 시리얼 모니터를 닫고 아두이노를 PC에서 분리합니다.
4. 데이터 전송 가능한 USB 케이블로 아두이노를 Pi 4에 연결합니다.

예제는 일반 Arduino `Serial`과 `LED_BUILTIN`을 사용합니다. 보드에 내장 LED가 없거나 USB 방식이 다르면 수신 코드를 보드에 맞게 바꿔야 합니다.

## 2. Pi에 설치

Raspberry Pi OS 64비트를 권장합니다. 이 저장소를 내려받아 압축을 풀거나 Git으로 복제한 뒤 Pi에 둡니다. 경로에 공백이 없는 폴더를 사용하세요.

Pi의 터미널에서 프로젝트 폴더를 열고 한 번 실행합니다.

```bash
bash setup_pi.sh
```

기본 카메라는 USB 웹캠입니다. Pi 카메라 모듈의 리본 케이블을 쓴다면 `bash setup_pi.sh csi`로 설치합니다. LiteRT 패키지 설치 가능 여부는 Pi OS의 Python 버전과 CPU 아키텍처에 따라 달라집니다.

## 3. 실행

수동으로 실행:

```bash
bash run.sh
```

리본 카메라: `bash run.sh --camera csi`. 종료: Ctrl+C.

Pi를 켤 때마다 자동 실행하려면 수동 실행을 종료한 뒤 한 번 설정합니다.

```bash
bash install_service.sh
```

리본 카메라는 `bash install_service.sh csi`를 사용합니다. 부팅 후 연결을 시도하며 장치가 없거나 끊기면 5초 뒤 재시도합니다.

상태 확인과 자동 시작 해제:

```bash
systemctl status road-snow.service
journalctl -u road-snow.service -f
sudo systemctl disable --now road-snow.service
```

자동 실행 중 수동 실행을 동시에 켜지 마세요. 같은 USB 포트를 사용합니다.

## 4. 신호 전달 방식

Pi가 카메라 프레임을 모델에 넣고, 판정 문자를 9600 baud USB 시리얼로 보냅니다. 아두이노는 문자를 읽습니다.

| 문자 | 의미 | 예제 LED |
|---|---|---|
| S | 주행면에 눈 또는 슬러시 있음 | 켜짐 |
| N | 주행면에 눈 없음 | 꺼짐 |
| U | 판단 보류 | 꺼짐 |

같은 판정이 3회 연속 나와야 S/N을 확정합니다. 낮은 점수에서는 U를 보냅니다. 아두이노는 3초간 수신이 없으면 LED를 끕니다. LED가 꺼진 것만으로 N과 U는 구분되지 않습니다. 다른 장치를 제어하려면 수신 코드의 `state`를 사용하세요.

## 5. VS Code에서 사용

VS Code 확장 없이도 Pi 터미널에서 실행됩니다. 편집할 때는 Microsoft의 Python 확장이 편리하지만 필수는 아닙니다. `.ino` 업로드는 Arduino IDE를 사용하면 됩니다. VS Code에서 실행한다면 Pi의 Python 가상환경 `.venv/bin/python`을 선택하세요. Windows용 가상환경은 Pi로 복사하지 말고 Pi에서 설치하세요.

## 6. 연결 문제

- USB 케이블과 보드 전원을 확인합니다. 시리얼 모니터가 열려 있으면 닫습니다.
- 여러 포트가 발견되면 `.venv/bin/python -m serial.tools.list_ports`로 확인합니다.
- `bash run.sh --port /dev/ttyACM0`처럼 지정할 수 있습니다. 서비스는 `bash install_service.sh usb /dev/ttyACM0`로 설정합니다.
- 권한 오류가 나면 `sudo usermod -aG dialout "$USER"` 실행 후 로그아웃하고 다시 로그인해야 할 수 있습니다.
- 카메라 위치와 조명에 따라 오분류할 수 있습니다. 실제 도로 사진에서 성능을 확인하세요.

## 자료와 참고

모델 학습 자료 중 UDOT 도로 상태 데이터의 출처: [UDOT CLASSIFICATION, UDOT WINTER ROAD CONDITIONS](https://universe.roboflow.com/udot-classification/udot-winter-road-conditions), CC BY 4.0. 이 Pi용 폴더에는 학습 사진을 넣지 않았습니다.

기존 프로젝트의 자료 조건은 [UDOT 출처 및 라이선스](https://github.com/parkjihoo0324/road-snow-data-model-/blob/main/evaluation/UDOT_DATASET_LICENSE.md), [BDD100K 라이선스](https://github.com/parkjihoo0324/road-snow-data-model-/blob/main/evaluation/BDD100K_LICENSE.md)를 참고하세요.

[pySerial 문서](https://pyserial.readthedocs.io/en/latest/shortintro.html) · [Raspberry Pi 카메라 문서](https://www.raspberrypi.com/documentation/accessories/camera-software.html)
