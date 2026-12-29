from scavenger_hunt.camera.frame_buffer import FrameBuffer
from threading import Thread
import cv2

class CameraService:
    def __init__(self, frameBuffer: FrameBuffer, camIndex: int, api: int) -> None:
        self.frame_buffer: FrameBuffer = frameBuffer
        self.running: bool = False
        self.camIndex: int = camIndex
        self.api: int = api
        self.cameraWork: Thread | None = None
        self.error: Exception | None = None

    # start the camera thread
    def start(self):
        if not self.running:
            self.error = None
            self.running = True
            self.cameraWork = Thread(target=self._capture_loop)
            self.cameraWork.start()

    # use opencv to capture frames, publishing it for subscribers to use
    def _capture_loop(self):
        cam: cv2.VideoCapture | None = None
        try:
            cam = cv2.VideoCapture(self.camIndex, self.api)
            if not cam.isOpened():
                raise RuntimeError(f"Could not open camera {self.camIndex} with api {self.api}")
            while self.running:
                success, frame = cam.read()
                if not success or frame is None:
                    raise RuntimeError(f"Could not capture frame.")
                self.frame_buffer.publish(frame)
        except Exception as e:
            self.error = e
        finally:
            try:
                if cam and cam.isOpened():
                    cam.release()
            finally:
                self.running = False
            
    # stop caputuring frames
    def stop(self):
        self.running = False
        if self.cameraWork:
            self.cameraWork.join()
            
