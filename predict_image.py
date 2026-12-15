"""Classify one road image with the exported TensorFlow Lite model."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

try:
    # Lightweight runtime preferred on Raspberry Pi.
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    # Windows/macOS and some Pi environments can use TensorFlow's interpreter.
    import tensorflow as tf

    Interpreter = tf.lite.Interpreter


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path, help="Path to a road photo")
    parser.add_argument("--model", type=Path, default=Path("road_snow.tflite"))
    parser.add_argument("--labels", type=Path, default=Path("labels.txt"))
    args = parser.parse_args()

    labels = [line.strip() for line in args.labels.read_text(encoding="utf-8").splitlines() if line.strip()]
    interpreter = Interpreter(model_path=str(args.model))
    interpreter.allocate_tensors()
    input_info = interpreter.get_input_details()[0]
    output_info = interpreter.get_output_details()[0]
    _, height, width, _ = input_info["shape"]

    image = Image.open(args.image).convert("RGB").resize((width, height))
    tensor = np.asarray(image, dtype=np.float32)[None, ...]
    # The model contains MobileNetV2 preprocessing; pass RGB pixels in [0,255].

    interpreter.set_tensor(input_info["index"], tensor.astype(input_info["dtype"]))
    interpreter.invoke()
    scores = interpreter.get_tensor(output_info["index"])[0]
    best = int(np.argmax(scores))
    print(f"판정: {'눈 있음' if labels[best] == 'snow' else '눈 없음'}")
    print(f"클래스: {labels[best]} | 신뢰도: {scores[best] * 100:.1f}%")
    print("참고: 신뢰도는 정확도 보증이 아니므로 다양한 실제 사진으로 확인해야 합니다.")


if __name__ == "__main__":
    main()
