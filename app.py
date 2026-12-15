"""Simple desktop window: choose a road photo and see snow/no-snow result."""

from __future__ import annotations

import tkinter as tk
import time
from pathlib import Path
from tkinter import filedialog, messagebox

import numpy as np
from PIL import Image, ImageTk

try:
    import cv2
except ImportError:
    cv2 = None

try:
    from tflite_runtime.interpreter import Interpreter
except ImportError:
    import tensorflow as tf

    Interpreter = tf.lite.Interpreter


ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "model" / "retrained" / "udot_v3" / "road_snow.tflite"
LABELS_PATH = ROOT / "model" / "retrained" / "udot_v3" / "labels.txt"


class SnowApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("도로 적설 판별")
        root.geometry("620x520")
        root.minsize(480, 400)

        tk.Label(root, text="도로에 눈이 쌓였는지 사진으로 확인", font=("Segoe UI", 17, "bold")).pack(pady=(22, 10))
        tk.Label(root, text="학습된 모델 폴더: model/retrained/udot_v3/road_snow.tflite", font=("Segoe UI", 10)).pack()

        button_row = tk.Frame(root)
        button_row.pack(pady=18)
        tk.Button(button_row, text="도로 사진 선택", font=("Segoe UI", 12), command=self.choose_image, padx=14, pady=8).pack(side="left", padx=5)
        tk.Button(button_row, text="웹캠 시작", font=("Segoe UI", 12), command=self.start_camera, padx=14, pady=8).pack(side="left", padx=5)
        tk.Button(button_row, text="웹캠 중지", font=("Segoe UI", 12), command=self.stop_camera, padx=14, pady=8).pack(side="left", padx=5)
        self.preview = tk.Label(root, text="선택한 사진이 여기에 표시됩니다", width=64, height=18, bg="#eeeeee")
        self.preview.pack(padx=20, fill="both", expand=True)
        self.result = tk.Label(root, text="", font=("Segoe UI", 16, "bold"))
        self.result.pack(pady=(12, 2))
        self.scores_label = tk.Label(root, text="", font=("Segoe UI", 11))
        self.scores_label.pack(pady=(0, 8))
        tk.Label(root, text="결과는 참고용입니다. 다양한 실제 도로 사진으로 확인하세요.", font=("Segoe UI", 9), fg="#555555").pack(pady=(0, 14))

        self.photo_ref = None
        self.interpreter = None
        self.labels = None
        self.camera = None
        self.camera_after_id = None
        self.last_inference_time = 0.0
        root.protocol("WM_DELETE_WINDOW", self.close)

    def load_model(self) -> bool:
        if not MODEL_PATH.exists() or not LABELS_PATH.exists():
            messagebox.showinfo(
                "모델 파일이 아직 없어요",
                "먼저 학습을 마쳐야 합니다. model/retrained/udot_v3 폴더에 road_snow.tflite와 labels.txt가 있어야 해요.\n\n"
                "README의 '데이터 넣기'와 '학습하기' 단계를 진행해 주세요.",
            )
            return False
        if self.interpreter is None:
            try:
                self.interpreter = Interpreter(model_path=str(MODEL_PATH))
                self.interpreter.allocate_tensors()
                self.labels = [s.strip() for s in LABELS_PATH.read_text(encoding="utf-8").splitlines() if s.strip()]
            except Exception as exc:
                messagebox.showerror("모델을 열 수 없어요", str(exc))
                return False
        return True

    def show_scores(self, scores: np.ndarray, live: bool = False) -> None:
        score_map = {name: float(scores[i]) for i, name in enumerate(self.labels)}
        snow = score_map.get("snow", 0.0)
        no_snow = score_map.get("no_snow", 0.0)
        top = max(snow, no_snow)
        prefix = "실시간 판정: " if live else "판정: "
        if top < 0.70 or abs(snow - no_snow) < 0.20:
            verdict, color = "판단 보류 (애매한 결과)", "#9a6700"
        elif snow > no_snow:
            verdict, color = "눈 있음 (눈/슬러시 감지)", "#b42318"
        else:
            verdict, color = "눈 없음", "#18794e"
        self.result.configure(text=prefix + verdict, fg=color)
        self.scores_label.configure(text=f"모델 점수 | 눈 있음: {snow * 100:.1f}%   눈 없음: {no_snow * 100:.1f}%")
    def choose_image(self) -> None:
        filename = filedialog.askopenfilename(
            title="도로 사진 선택",
            filetypes=[("이미지 파일", "*.jpg *.jpeg *.png *.bmp *.webp"), ("모든 파일", "*.*")],
        )
        if not filename:
            return
        self.stop_camera(update_message=False)
        if not self.load_model():
            return
        try:
            image = Image.open(filename).convert("RGB")
            shown = image.copy()
            shown.thumbnail((560, 320))
            self.photo_ref = ImageTk.PhotoImage(shown)
            self.preview.configure(image=self.photo_ref, text="", height=320)

            input_info = self.interpreter.get_input_details()[0]
            output_info = self.interpreter.get_output_details()[0]
            _, height, width, _ = input_info["shape"]
            resized = image.resize((width, height))
            tensor = np.asarray(resized, dtype=np.float32)[None, ...]
            self.interpreter.set_tensor(input_info["index"], tensor.astype(input_info["dtype"]))
            self.interpreter.invoke()
            scores = self.interpreter.get_tensor(output_info["index"])[0]
            self.show_scores(scores, live=self.camera is not None)
        except Exception as exc:
            messagebox.showerror("사진을 판별하지 못했어요", str(exc))

    def start_camera(self) -> None:
        if cv2 is None:
            messagebox.showerror(
                "웹캠 기능을 사용할 수 없어요",
                "웹캠 기능에는 OpenCV가 필요합니다. 프로젝트 Python 환경에 opencv-python을 설치한 뒤 다시 실행해 주세요.",
            )
            return
        if not self.load_model():
            return
        if self.camera is not None:
            return

        camera = cv2.VideoCapture(0)
        if not camera.isOpened():
            camera.release()
            messagebox.showerror(
                "웹캠을 열 수 없어요",
                "카메라가 연결되어 있는지 확인하고, 다른 앱이 웹캠을 사용 중이면 닫은 뒤 다시 시도해 주세요.",
            )
            return
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.camera = camera
        self.last_inference_time = 0.0
        self.result.configure(text="웹캠 영상 분석 중…")
        self.update_camera_frame()

    def update_camera_frame(self) -> None:
        if self.camera is None:
            return
        ok, frame = self.camera.read()
        if not ok:
            self.stop_camera(update_message=False)
            messagebox.showerror("웹캠 영상을 읽지 못했어요", "웹캠 연결을 확인한 뒤 다시 시작해 주세요.")
            return

        now = time.monotonic()
        if now - self.last_inference_time >= 0.5:
            try:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                image = Image.fromarray(rgb)
                input_info = self.interpreter.get_input_details()[0]
                output_info = self.interpreter.get_output_details()[0]
                _, height, width, _ = input_info["shape"]
                resized = image.resize((width, height))
                tensor = np.asarray(resized, dtype=np.float32)[None, ...]
                self.interpreter.set_tensor(input_info["index"], tensor.astype(input_info["dtype"]))
                self.interpreter.invoke()
                scores = self.interpreter.get_tensor(output_info["index"])[0]
                self.show_scores(scores, live=self.camera is not None)
                self.last_inference_time = now
            except Exception as exc:
                self.stop_camera(update_message=False)
                messagebox.showerror("웹캠 화면을 판별하지 못했어요", str(exc))
                return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        preview = Image.fromarray(rgb_frame)
        preview.thumbnail((560, 320))
        self.photo_ref = ImageTk.PhotoImage(preview)
        self.preview.configure(image=self.photo_ref, text="", height=320)
        self.camera_after_id = self.root.after(30, self.update_camera_frame)

    def stop_camera(self, update_message: bool = True) -> None:
        if self.camera_after_id is not None:
            self.root.after_cancel(self.camera_after_id)
            self.camera_after_id = None
        if self.camera is not None:
            self.camera.release()
            self.camera = None
            if update_message:
                self.result.configure(text="웹캠이 중지되었습니다")

    def close(self) -> None:
        self.stop_camera(update_message=False)
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    SnowApp(window)
    window.mainloop()
