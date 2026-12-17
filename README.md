## 최신 라즈베리 파이 눈 인식 프로그램

[Pi 4용 설치 및 아두이노 USB 통신 설명서](raspberry-pi-road-snow/README.md) · [프로그램 폴더](raspberry-pi-road-snow/)

---

# Road Snow Classifier — training project

A beginner-friendly experimental classifier for deciding whether visible snow or slush is on a road surface.

- snow: snow or slush is visible on the roadway
- no_snow: no snow on the roadway; wet asphalt belongs here

## Contents

- app.py — desktop app for photo selection and webcam inference
- train.py — MobileNetV2 transfer learning and TFLite export
- predict_image.py — single-image TFLite inference
- evaluate_images.py — evaluation on held-out images
- data — 1,182 training images: 588 snow and 594 no_snow
- model/retrained/udot_v3 — Keras and TFLite models plus labels
- evaluation — evaluation samples, source manifests, and license notes

## Setup on Windows

Use Python 3.11. Create a virtual environment in this folder, then install TensorFlow 2.15.1, NumPy 1.26.4, Pillow, and OpenCV 4.11.0.86. The virtual environment itself is not included in this repository.

After setup, run run_app.bat to open the desktop app.

## Train

Run: python train.py --data data --out model/retrained/udot_v3 --epochs 12

## Evaluate

Run: python evaluate_images.py --model model/retrained/udot_v3/road_snow.tflite --labels model/retrained/udot_v3/labels.txt --data evaluation

The included external evaluation currently has nine no_snow images and no snow-class holdout, so it does not measure full two-class performance. The reported training validation score uses a random split and may not represent performance on new cameras or locations.

## Licenses and attribution

The data combines multiple sources with different terms. Read the license notes and manifests in evaluation before redistributing any images. The BDD100K terms and UDOT attribution are included there.

## Limitations

This is an educational prototype. Model scores are not calibrated probabilities or guarantees of accuracy. Do not use it for driving or road-safety decisions. Camera viewpoint, lighting, weather, blur, and screen reflections can change predictions.