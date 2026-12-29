from threading import Lock, Condition
from numpy import ndarray

class FrameBuffer:
    def __init__(self) -> None:
        self.frame_id: int = 0
        self.frame: ndarray | None = None
        self.lock: Lock = Lock()
        self.available = Condition(self.lock)
        self.running: bool = True

    def publish(self, frame: ndarray) -> None:
        with self.available:
            self.frame = frame
            self.frame_id += 1
            self.available.notify()

    def get_latest(self) -> tuple[ndarray | None, int]:
        with self.available:
            return (self.frame, self.frame_id)

    def wait_for_frame(self, processed: int) -> tuple[ndarray, int] | None:
        with self.available:
            self.available.wait_for(
                lambda: self._wait_for_frame(processed)
            )
            if self.frame_id > processed and self.running:
                return (self.frame, self.frame_id)
            elif not self.running:
                return None
            
    def _wait_for_frame(self, processed) -> bool:
        if self.frame_id > processed or not self.running:
            return True
        return False

    def stop(self) -> None:
        with self.available:
            self.running = False
            self.available.notify_all()
