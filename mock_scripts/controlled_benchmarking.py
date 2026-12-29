import cv2
from torch import tensor, Tensor
# import the model and pretrained weights
from torchvision.models.detection import (
    ssdlite320_mobilenet_v3_large,
    SSDLite320_MobileNet_V3_Large_Weights,
    fasterrcnn_mobilenet_v3_large_320_fpn,
    FasterRCNN_MobileNet_V3_Large_320_FPN_Weights
)
from torchvision.models import WeightsEnum
import torch
from cv2.typing import MatLike
from cv2 import imshow, waitKey
from time import time, perf_counter
import numpy as np

def main():
    models = [
        (ssdlite320_mobilenet_v3_large, SSDLite320_MobileNet_V3_Large_Weights.DEFAULT),
        (fasterrcnn_mobilenet_v3_large_320_fpn, FasterRCNN_MobileNet_V3_Large_320_FPN_Weights.DEFAULT),
    ]
    benchmark(models)
    
def model_inference_latency(forward_pass: callable) -> tuple[any, float]:
    before = perf_counter()
    predictions = forward_pass()
    after = perf_counter()
    t = (after - before)
    return (predictions, t)

def benchmark(models: list[tuple[callable, WeightsEnum]]) -> None:
    """Run each model factory on the same preprocessed webcam frames."""
    if not models:
        return

    warmup_count = 10
    sample_count = 100
    frames: list[Tensor] = []

    # Capture once and release the camera before loading either model.
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    try:
        if not cam.isOpened():
            raise RuntimeError("Could not open camera 0.")
        for i in range(warmup_count + sample_count):
            success, frame = cam.read()
            if not success or frame is None:
                raise RuntimeError(f"Could not capture frame {i + 1}.")
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frames.append(torch.from_numpy(rgb).permute(2, 0, 1).float() / 255)
    finally:
        cam.release()

    for create_model, weights in models:
        model = create_model(weights=weights)
        model.eval()
        samples = np.empty(sample_count, dtype=np.float64)
        with torch.inference_mode():
            for frame in frames[:warmup_count]:
                model([frame])

            for i, frame in enumerate(frames[warmup_count:]):
                _, latency = model_inference_latency(lambda: model([frame]))
                samples[i] = latency * 1000

        mean_ms = samples.mean()
        print(f"\n{type(model).__name__} ({weights})")
        print(f"Inference latency ({sample_count} frames, {warmup_count} warm-up passes excluded)")
        print(f"Minimum: {samples.min():.2f} ms")
        print(f"Maximum: {samples.max():.2f} ms")
        print(f"Mean: {mean_ms:.2f} ms")
        print(f"Median: {np.median(samples):.2f} ms")
        print(f"P95: {np.percentile(samples, 95):.2f} ms")
        if mean_ms > 0:
            print(f"Theoretical inference FPS: {1000 / mean_ms:.2f}")
        del model


if __name__ == "__main__":
    main()