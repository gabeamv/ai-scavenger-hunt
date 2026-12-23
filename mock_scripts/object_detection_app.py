import cv2
from torch import tensor
# import the model and pretrained weights
from torchvision.models.detection import (
    ssdlite320_mobilenet_v3_large,
    SSDLite320_MobileNet_V3_Large_Weights
)
import torch
from cv2.typing import MatLike
from cv2 import imshow, waitKey

def main():
    # Setup the model
    weights = SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
    ssd = ssdlite320_mobilenet_v3_large(weights=weights)
    ssd.eval()
    assert ssd.training is False
    # Instantiate camera and allocate space for the frame
    cam = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    frame: MatLike | None = None
    try:
        predictions: list[dict] | None = None # store the list of predictions received from the model
        while 1:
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
                predictions = ssd([scaled_frame_tensor])
            if predictions: # If there are predictions...
                # Filter the predictions that have confidence score by 0.7
                for prediction in predictions:
                    keep = prediction["scores"] >= 0.7
                    prediction["scores"] = prediction["scores"][keep]
                    prediction["labels"] = prediction["labels"][keep]
                    prediction["boxes"] = prediction["boxes"][keep]
                    BOX_COLOR = (0, 255, 0) # color of prediction box
                    FONT_COLOR = (255, 255, 255)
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
                cam.release()
                break
    finally:
        cam.release()

if __name__ == "__main__":
    main()