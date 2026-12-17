"""Road-surface classification and camera input, independent of transport."""
from pathlib import Path

import numpy as np
from PIL import Image

try:
    from ai_edge_litert.interpreter import Interpreter
except ImportError:
    try:
        from tflite_runtime.interpreter import Interpreter
    except ImportError:
        from tensorflow.lite import Interpreter

ROOT = Path(__file__).resolve().parent


class Classifier:
    def __init__(self):
        self.labels = (ROOT / "labels.txt").read_text(encoding="utf-8").split()
        if len(self.labels) != 2 or set(self.labels) != {"snow", "no_snow"}:
            raise ValueError("labels.txt must match the model output order")
        self.model = Interpreter(model_path=str(ROOT / "road_snow.tflite"), num_threads=2)
        self.model.allocate_tensors()
        self.inp = self.model.get_input_details()[0]
        self.out = self.model.get_output_details()[0]

    def classify(self, rgb):
        _, height, width, channels = self.inp["shape"]
        if channels != 3:
            raise ValueError("Expected a three channel image model")
        image = np.asarray(Image.fromarray(rgb).resize((int(width), int(height))), dtype=np.float32)[None]
        dtype = self.inp["dtype"]
        if np.issubdtype(dtype, np.integer):
            scale, zero = self.inp["quantization"]
            if scale <= 0:
                raise ValueError("Missing input quantization scale")
            limits = np.iinfo(dtype)
            image = np.clip(np.rint(image / scale + zero), limits.min, limits.max)
        self.model.set_tensor(self.inp["index"], image.astype(dtype))
        self.model.invoke()
        scores = self.model.get_tensor(self.out["index"])[0].astype(np.float32)
        if np.issubdtype(self.out["dtype"], np.integer):
            scale, zero = self.out["quantization"]
            if scale <= 0:
                raise ValueError("Missing output quantization scale")
            scores = (scores - zero) * scale
        values = dict(zip(self.labels, scores))
        snow, clear = float(values["snow"]), float(values["no_snow"])
        if not np.isfinite(snow + clear) or max(snow, clear) < 0.70 or abs(snow - clear) < 0.20:
            return "U", snow, clear
        return ("S" if snow > clear else "N"), snow, clear


class Camera:
    def __init__(self, kind, index=0):
        self.usb = self.csi = None
        if kind == "usb":
            import cv2
            self.usb = cv2.VideoCapture(index)
            if not self.usb.isOpened():
                self.usb.release()
                raise RuntimeError("Cannot open USB camera")
            self.usb.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.usb.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        elif kind == "csi":
            from picamera2 import Picamera2
            self.csi = Picamera2()
            try:
                self.csi.configure(self.csi.create_video_configuration(main={"format": "RGB888", "size": (640, 480)}))
                self.csi.start()
            except Exception:
                self.csi.close()
                raise
        else:
            raise ValueError("Unknown camera type")

    def read(self):
        if self.usb is not None:
            ok, bgr = self.usb.read()
            if not ok:
                raise RuntimeError("USB camera frame unavailable")
        else:
            # Picamera2 RGB888 is BGR ordered in the NumPy array.
            bgr = self.csi.capture_array()
        return np.ascontiguousarray(bgr[:, :, ::-1])

    def close(self):
        if self.usb is not None:
            self.usb.release()
        if self.csi is not None:
            self.csi.stop()
            self.csi.close()
