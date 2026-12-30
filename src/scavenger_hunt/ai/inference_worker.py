from scavenger_hunt.camera.frame_buffer import FrameBuffer
from scavenger_hunt.game.game import CONFIDENCE_THRESHOLD
from threading import Thread
from torch import Tensor
# import the model and pretrained weights
from torchvision.models import WeightsEnum
from torch.nn import Module
from threading import Lock
from typing import Callable
import numpy as np
import torch
import cv2

class InferenceWorker:
    def __init__(self, frameBuffer: FrameBuffer, model: Callable[..., Module], weights: WeightsEnum):
        self.frame_buffer: FrameBuffer = frameBuffer
        self.frame_id: int = 0
        self.weights = weights
        self.model: Module = model(weights=self.weights)
        self.inferenceWork: Thread | None = None
        self.running: bool = False
        self.error: Exception | None = None
        # Label names align with the filtered score and box tensors.
        self.latest_prediction: list[dict[str, Tensor | list[str]]] | None = None
        self.lock = Lock()

    # start the inferencing thread
    def start(self) -> None:
        if not self.running:
            self.error = None
            self.running = True
            self.inferenceWork = Thread(target=self._inference_loop)
            self.inferenceWork.start()

    # Loop for inferencing once started
    def _inference_loop(self) -> None:
        try:
            categories = self.weights.meta["categories"] # categories to convert label id to name
            self.model.eval()
            while self.running:
                # get the frame and frame id.
                frame: tuple[np.ndarray, int] | None = self.frame_buffer.wait_for_frame(self.frame_id)
                if not frame:
                    break
                frame, frame_id = frame
                # preprocess frames from opencv to pytorch
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                # convert to tensor, put rgb values in front, scale
                tensor: Tensor = torch.from_numpy(rgb).permute(2, 0, 1).float() / 255
                with torch.inference_mode():
                    predictions = self.model([tensor]) # forward pass
                    for prediction in predictions:
                        keep = prediction["scores"] >= CONFIDENCE_THRESHOLD # filter by specific score
                        for key in ("scores", "labels", "boxes"):
                            prediction[key] = prediction[key][keep]
                        # use the name of label instead of id
                        prediction["labels"] = [
                            categories[label_id] for label_id in prediction["labels"].tolist()
                        ]
                    # safely update shared instance variable
                    with self.lock:
                        self.frame_id = frame_id
                        self.latest_prediction = predictions
        except Exception as e:
            self.error = e
        finally:
            self.running = False          

    # Return the latest prediction with the frame id
    def get_latest_prediction(self) -> tuple[list[dict[str, Tensor | list[str]]], int] | None:
        with self.lock:
            if self.latest_prediction:
                prediction, frame_id = self.latest_prediction, self.frame_id
                return (prediction, frame_id)
            
    # stop infernencing
    def stop(self):
        self.running = False
        if self.inferenceWork:
            self.inferenceWork.join()

    # reset the inference worker when playing again to prepare for frame receiving, inferencing, and publishing
    def reset(self):
        with self.lock:
            self.frame_id = 0
            self.error = None
            self.latest_prediction = None


