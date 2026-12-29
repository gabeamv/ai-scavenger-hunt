import tkinter as tk
from scavenger_hunt.game_controller import GameController
from scavenger_hunt.game.game import Game
from scavenger_hunt.ai.inference_worker import InferenceWorker
from scavenger_hunt.camera.camera_service import CameraService
from scavenger_hunt.camera.frame_buffer import FrameBuffer
from torchvision.models.detection import (
    ssdlite320_mobilenet_v3_large,
    SSDLite320_MobileNet_V3_Large_Weights,
    fasterrcnn_mobilenet_v3_large_320_fpn,
    FasterRCNN_MobileNet_V3_Large_320_FPN_Weights
)
from torchvision.models import WeightsEnum
from torch.nn import Module
from typing import Callable
from cv2 import CAP_DSHOW


def main():
    models = [
        (ssdlite320_mobilenet_v3_large, SSDLite320_MobileNet_V3_Large_Weights.DEFAULT),
        (fasterrcnn_mobilenet_v3_large_320_fpn, FasterRCNN_MobileNet_V3_Large_320_FPN_Weights.DEFAULT),
    ]
    callableModel, weights = prompt_models(models)

    window = tk.Tk()
    window.title("AI Scavenger Hunt")
    width = 960
    height = 720
    window.geometry(f"{width}x{height}")
    window.minsize(width, height)
    

    frame_buffer: FrameBuffer = FrameBuffer()
    camera_service: CameraService = CameraService(frame_buffer, 0, CAP_DSHOW) # TODO: user input this
    inference: InferenceWorker = InferenceWorker(frame_buffer, callableModel, weights)
    game_controller = GameController(window, Game(), frame_buffer, camera_service, inference)
    game_controller.show_screen(game_controller.menu)

    window.mainloop()

def prompt_models(models: list[tuple[Callable[..., Module], WeightsEnum]]) -> tuple[Callable[..., Module], WeightsEnum]:
    while 1:
        choice: int = int(input(prompt_models_str()))
        if choice in range(0, len(models)):
            return models[choice]
        
def prompt_models_str() -> str:
    return "Please pick a model (q to quit):\n0. SSDLite320 MobileNetV3-Large\n1. Faster R-CNN MobileNetV3-Large 320 FPN\n"

def prompt_camIdx_api() -> None:
    pass

# TODO: user input camera index and api

if __name__ == "__main__":
    main()