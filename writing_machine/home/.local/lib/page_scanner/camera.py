"""The webcam (OpenCV, V4L2) read in a background thread; `latest()` gives the newest frame (BGR numpy array).
The camera is only open while the scanner runs; `stop()` releases it (its light goes off)."""
import threading
import time

import cv2


class Camera:
    def __init__(self, index=0, size=(1280, 720)):
        self.index, self.size = index, size
        self.frame, self.count, self.error = None, 0, None
        self.lock = threading.Lock()
        self.running = False

    def start(self):
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _loop(self):
        cap = cv2.VideoCapture(self.index, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.size[0]); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.size[1])
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            self.error = "No camera found."
            return
        fails = 0
        while self.running:
            ok, f = cap.read()
            if not ok:
                fails += 1
                if fails > 30:
                    self.error = "The camera stopped sending pictures."
                    break
                time.sleep(0.05)
                continue
            fails = 0
            with self.lock:
                self.frame, self.count = f, self.count + 1
        cap.release()

    def latest(self):
        with self.lock:
            return self.frame, self.count

    def stop(self):
        self.running = False
