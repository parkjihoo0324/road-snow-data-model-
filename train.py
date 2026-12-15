"""Train a small snow/no-snow road image classifier and export it to TFLite.

Dataset layout (put images in these two folders):
  data/snow/       road has visible snow or slush
  data/no_snow/    road has no snow (wet pavement belongs here)

Run in Google Colab or another computer with TensorFlow installed:
  python train.py --data data --out model
"""

from __future__ import annotations

import argparse
from pathlib import Path

import tensorflow as tf

IMAGE_SIZE = (224, 224)
CLASS_NAMES = ["no_snow", "snow"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("model"))
    parser.add_argument("--epochs", type=int, default=12)
    args = parser.parse_args()

    for name in CLASS_NAMES:
        folder = args.data / name
        if not folder.exists() or not any(folder.glob("*")):
            raise SystemExit(f"Add image files to {folder} first.")

    train_ds = tf.keras.utils.image_dataset_from_directory(
        args.data,
        class_names=CLASS_NAMES,
        validation_split=0.2,
        subset="training",
        seed=42,
        image_size=IMAGE_SIZE,
        batch_size=16,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        args.data,
        class_names=CLASS_NAMES,
        validation_split=0.2,
        subset="validation",
        seed=42,
        image_size=IMAGE_SIZE,
        batch_size=16,
    )

    # MobileNetV2 is compact and starts from general visual features learned
    # from ImageNet. It is fine-tuned here for the two road-surface classes.
    base = tf.keras.applications.MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3), include_top=False, weights="imagenet"
    )
    base.trainable = False
    inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3))
    x = tf.keras.applications.mobilenet_v2.preprocess_input(inputs)
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.2)(x)
    outputs = tf.keras.layers.Dense(2, activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    args.out.mkdir(parents=True, exist_ok=True)
    model.fit(train_ds, validation_data=val_ds, epochs=args.epochs)
    loss, accuracy = model.evaluate(val_ds, verbose=0)
    print(f"Validation accuracy: {accuracy:.3f} (loss {loss:.3f})")

    keras_path = args.out / "road_snow.keras"
    tflite_path = args.out / "road_snow.tflite"
    model.save(keras_path)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    tflite_path.write_bytes(converter.convert())
    (args.out / "labels.txt").write_text("\n".join(CLASS_NAMES) + "\n", encoding="utf-8")
    print(f"Saved {keras_path}, {tflite_path}, and labels.txt")
    print("Copy road_snow.tflite and labels.txt to the Raspberry Pi for image inference.")


if __name__ == "__main__":
    main()
