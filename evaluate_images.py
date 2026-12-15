"""Evaluate a TFLite road-snow model on labeled folders kept out of training."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    import tensorflow as tf

    Interpreter = tf.lite.Interpreter


CLASS_NAMES = ("no_snow", "snow")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("evaluation"))
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    args = parser.parse_args()

    labels = [line.strip() for line in args.labels.read_text(encoding="utf-8").splitlines() if line.strip()]
    if labels != list(CLASS_NAMES):
        raise SystemExit(f"Unexpected labels in {args.labels}: {labels}. Expected {list(CLASS_NAMES)}")

    samples = [(label, path) for label in CLASS_NAMES
               for path in sorted((args.data / label).rglob("*"))
               if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS]
    if not samples:
        raise SystemExit(f"No labeled images found under {args.data}\\no_snow and {args.data}\\snow.")

    interpreter = Interpreter(model_path=str(args.model))
    interpreter.allocate_tensors()
    input_info = interpreter.get_input_details()[0]
    output_info = interpreter.get_output_details()[0]
    _, height, width, _ = input_info["shape"]
    correct_by_class = {name: 0 for name in CLASS_NAMES}
    count_by_class = {name: 0 for name in CLASS_NAMES}
    matrix = {actual: {predicted: 0 for predicted in CLASS_NAMES} for actual in CLASS_NAMES}

    print(f"Model: {args.model}")
    print(f"Evaluation folder: {args.data}")
    for actual, path in samples:
        try:
            image = Image.open(path).convert("RGB").resize((width, height))
        except Exception as exc:
            print(f"SKIP {path}: {exc}")
            continue

        tensor = np.asarray(image, dtype=np.float32)[None, ...]
        interpreter.set_tensor(input_info["index"], tensor.astype(input_info["dtype"]))
        interpreter.invoke()
        scores = interpreter.get_tensor(output_info["index"])[0]
        predicted_index = int(np.argmax(scores))
        predicted = labels[predicted_index]
        score = float(scores[predicted_index])

        count_by_class[actual] += 1
        matrix[actual][predicted] += 1
        if predicted == actual:
            correct_by_class[actual] += 1
        print(f"{actual:7s} -> {predicted:7s} ({score * 100:5.1f}%)  {path.name}")

    total = sum(count_by_class.values())
    correct = sum(correct_by_class.values())
    print("\nConfusion matrix (rows=actual, columns=predicted):")
    print(f"{'actual':10s} {'no_snow':>10s} {'snow':>10s}")
    for actual in CLASS_NAMES:
        print(f"{actual:10s} {matrix[actual]['no_snow']:10d} {matrix[actual]['snow']:10d}")

    print("\nAccuracy by actual class:")
    for label in CLASS_NAMES:
        count = count_by_class[label]
        if count:
            accuracy = correct_by_class[label] / count
            print(f"{label}: {correct_by_class[label]}/{count} ({accuracy * 100:.1f}%)")
        else:
            print(f"{label}: no evaluation images")
    print(f"Overall: {correct}/{total} ({correct / total * 100:.1f}%)")
    if not all(count_by_class.values()):
        print("WARNING: both classes are needed for a meaningful overall score.")


if __name__ == "__main__":
    main()
