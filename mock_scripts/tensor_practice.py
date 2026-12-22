"""Capture one unmodified BGR frame for PyTorch practice."""

import cv2
from torch import tensor
# import the model and pretrained weights
from torchvision.models.detection import (
    ssdlite320_mobilenet_v3_large,
    SSDLite320_MobileNet_V3_Large_Weights
)
import torch

# Capture a frame from camera.
def capture_frame():
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW) # windows backed dshow for camera on windows
    try:
        if not camera.isOpened():
            raise RuntimeError("Could not open camera 0.")
        success, frame = camera.read()
        if not success or frame is None:
            raise RuntimeError("Could not capture a frame.")
        return frame
    finally:
        camera.release()


def main():
    frame = capture_frame() # capture a frame 
    print("NumPy:", frame.shape, frame.dtype)
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) # convert cv2 frame from BGR to RGB
    # Try converting this frame to a PyTorch tensor here.
    py_tensor = tensor(frame) # convert cv2 frame into torch tensor
    py_tensor = py_tensor.permute(2, 0, 1) # put the channels at the front
    scaled_tensor = py_tensor.float() / 255 # scale the data
    print(scaled_tensor.device)
    # download the model using the trained weights
    weights = SSDLite320_MobileNet_V3_Large_Weights.DEFAULT # get the default pretrained weights
    ssd = ssdlite320_mobilenet_v3_large(weights=weights) # put the weights into the model
    ssd.eval() # set model on evaluation mode
    assert ssd.training is False # verify model is not in training mode
    # allocate a list for dictionaries, each dictionary is an object with prediction data (confidence scores, labels, and points for a box)
    preds: list[dict] | None = [] 
    # pass in the frame using inference mode to get predictions
    with torch.inference_mode():
        preds = ssd([scaled_tensor])
    predicted_items = []
    if preds:
        for pred in preds:
            keep = pred["scores"] >= 0.7
            scores = pred["scores"][keep]
            labels = pred["labels"][keep]
            boxes = pred["boxes"][keep]
            preds_filtered = list(zip(scores, labels, boxes))
            for pred_filtered in preds_filtered:
                print(f"item: {weights.meta["categories"][pred_filtered[1]]}, score: {pred_filtered[0]}, boxes: {pred_filtered[2]}")
                predicted_items.append((weights.meta["categories"][pred_filtered[1]], pred_filtered[0], pred_filtered[2]))
    toDraw = []
    for i in range(len(predicted_items)):
        # Convert coordinates to integers
        x1, y1, x2, y2 = int(predicted_items[i][-1][0]), int(predicted_items[i][-1][1]), int(predicted_items[i][-1][2]), int(predicted_items[i][-1][3]) 
        topLeft, bottomRight = (x1, y1), (x2, y2)
        toDraw.append([predicted_items[i][0], predicted_items[i][1], (topLeft, bottomRight)]) 
    GREEN = (0, 255, 0)
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    for label, confidence, coords in toDraw:
        topLeft, bottomRight = coords[0], coords[1]
        frame = cv2.rectangle(frame, topLeft, bottomRight, GREEN)
        # loop expected to only be one item, don't mind the hardcoded index
        text = f"label: {label}, confidence: {confidence:.2%}"
        frame = cv2.putText(frame, text, topLeft, cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255))
    cv2.imshow("Live", frame)
    while 1:
        if (cv2.waitKey(5) >= 0):
            break
            
if __name__ == "__main__":
    main()
