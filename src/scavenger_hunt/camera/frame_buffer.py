from threading import Lock, Condition
from numpy import ndarray

class FrameBuffer:
    def __init__(self) -> None:
        self.frame_id: int = 0
        self.frame: ndarray | None = None
        self.lock: Lock = Lock()
        self.available = Condition(self.lock)
        self.running: bool = True

    # notify all subscribers that frame is ready to be received
    def publish(self, frame: ndarray) -> None:
        with self.available:
            self.frame = frame
            self.frame_id += 1
            self.available.notify()

    # UI gets the most recent frame recorded.
    def get_latest(self) -> tuple[ndarray | None, int]:
        with self.available:
            return (self.frame, self.frame_id)

    # Inferencing gets frame that is new or none depending on if their frame id doesnt match with the current frame id.
    def wait_for_frame(self, processed: int) -> tuple[ndarray, int] | None:
        with self.available:
            # when thread awakes, check to see if we need to check if a frame needs to be processed or not
            # depending on if recent frames were read and if the buffer is still running 
            self.available.wait_for(
                lambda: self._wait_for_frame(processed)
            )
            if self.frame_id > processed and self.running:
                return (self.frame, self.frame_id)
            elif not self.running:
                return None
            
    # condition on if inferencing should chheck to receive a frame or not
    def _wait_for_frame(self, processed) -> bool:
        if self.frame_id > processed or not self.running:
            return True
        return False

    # notify all subscribers that frame_buffer as stopped receiving frames
    def stop(self) -> None:
        with self.available:
            self.running = False
            self.available.notify_all()

    # reset the frame buffer when playing again to prepare for frame receiving and publishing
    def reset(self) -> None:
        with self.available:
            self.running = True
            self.frame_id = 0
            self.frame = None

