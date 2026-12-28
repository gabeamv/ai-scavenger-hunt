import cv2
from torch import tensor, Tensor
# import the model and pretrained weights
from torchvision.models.detection import (
    ssdlite320_mobilenet_v3_large,
    SSDLite320_MobileNet_V3_Large_Weights,
    fasterrcnn_mobilenet_v3_large_320_fpn,
    FasterRCNN_MobileNet_V3_Large_320_FPN_Weights
)
import torch
from cv2.typing import MatLike
from cv2 import imshow, waitKey
from time import time, perf_counter
import numpy as np

def main():
    # Setup the model
    #weights = SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
    #ssd = ssdlite320_mobilenet_v3_large(weights=weights)
    #ssd.eval()
    ##assert ssd.training is False
    weights = FasterRCNN_MobileNet_V3_Large_320_FPN_Weights.DEFAULT
    faster_cnn = fasterrcnn_mobilenet_v3_large_320_fpn(weights=weights)
    faster_cnn.eval()
    assert faster_cnn.training is False
    # Instantiate camera and allocate space for the frame
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    frame: MatLike | None = None

    # Benchmarking data
    inference_latency_ms = np.empty(100, dtype=np.float64)
    sample_count = 0
    warmup_count = 0

    try:
        predictions: list[dict] | None = None # store the list of predictions received from the model
        while 1: #sample_count < len(inference_latency_ms):
            if not cam.isOpened():
                raise RuntimeError("Could not open camera 0.")
            # Caputure and validate frame.
            success, frame = cam.read()
            if not success or frame is None:
                raise RuntimeError("Could not capture a frame.")
            # Preprocess frame before inference.
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) # Convert BGR to RGB, pytorch expects RGB
            frame_tensor = tensor(frame) # convert cv2 frame into torch tensor
            frame_tensor = frame_tensor.permute(2, 0, 1)
            scaled_frame_tensor = frame_tensor.float() / 255 # rescale images to [0.0, 1.0]
            # run inference mode and pass the scaled frame data to the model
            with torch.inference_mode():
                #predictions, latency = model_inference_latency(lambda: ssd([scaled_frame_tensor]))
                predictions, latency = model_inference_latency(lambda: faster_cnn([scaled_frame_tensor]))
            # 10 inferences to warm up
            #if warmup_count < 10:
                #warmup_count += 1
            #else:
            #inference_latency_ms[sample_count] = latency * 1000
            #sample_count += 1
            if predictions: # If there are predictions...
                # Filter the predictions that have confidence score by 0.7
                for prediction in predictions:
                    keep = prediction["scores"] >= 0.7
                    prediction["scores"] = prediction["scores"][keep]
                    prediction["labels"] = prediction["labels"][keep]
                    prediction["boxes"] = prediction["boxes"][keep]
                    BOX_COLOR = (0, 255, 0) # color of prediction box
                    FONT_COLOR = (0, 0, 255)
                    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR) # convert the frame back into BGR format
                    # Draw the frame with the label, box, and confidence score
                    for label, box, confidence in zip(prediction["labels"], prediction["boxes"], prediction["scores"]):
                        itemName = weights.meta["categories"][label]
                        topLeft, bottomRight = (int(box[0]), int(box[1])), (int(box[2]), int(box[3]))
                        frame = cv2.rectangle(frame, topLeft, bottomRight, BOX_COLOR)
                        text = f"label: {itemName}, confidence: {confidence:.2%}"
                        frame = cv2.putText(frame, text, topLeft, cv2.FONT_HERSHEY_SIMPLEX, 1, FONT_COLOR)
            imshow("Object Detection Application", frame) # Display the frame
            # wait for a key to be pressed to terminate the application
            if (waitKey(5) >= 0):
                break
    finally:
        cam.release()
    # A keypress may end the run before the array is full.
    """
    samples = inference_latency_ms[:sample_count]
    mean_ms = samples.mean()
    print(f"Inference latency ({sample_count} frames)")
    print(f"Minimum: {samples.min():.2f} ms")
    print(f"Maximum: {samples.max():.2f} ms")
    print(f"Mean: {mean_ms:.2f} ms")
    print(f"Median: {np.median(samples):.2f} ms")
    print(f"P95: {np.percentile(samples, 95):.2f} ms")
    if mean_ms > 0:
        print(f"Theoretical inference FPS: {1000 / mean_ms:.2f}")
    """

def model_inference_latency(forward_pass: callable) -> tuple[any, float]:
    before = perf_counter()
    predictions = forward_pass()
    after = perf_counter()
    t = (after - before)
    return (predictions, t)

if __name__ == "__main__":
    main()
