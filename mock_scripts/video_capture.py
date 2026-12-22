from cv2 import VideoCapture
from cv2 import imshow, waitKey
from cv2.typing import MatLike
import cv2
import numpy as np

def main():
    # Instantiate VideoCapture object
    cap = VideoCapture(index=0, apiPreference=cv2.CAP_DSHOW)
    frame: MatLike | None = None
    print("Video capture Instantiated")
    if not cap.isOpened():
        print("cap is not opened.")
    # camera loop to iteratively capture frames from camera then store it
    try:
        while 1:
            if not cap.isOpened():
                print("cap is not opened")
                break
            (grabbed, frame) = cap.read(frame)
            print(len(frame), len(frame[0]))
            if not grabbed:
                print("no frames grabbed")
            # show stored frames in a gui
            mid_y = len(frame) // 2
            mid_x = len(frame[0]) // 2
            """
            for i in range(mid_y - 50, mid_y + 51):
                for j in range(mid_x - 50, mid_x + 51):
                    frame[i][j][0] = frame[i][j][1] = 0
                    frame[i][j][2] = 255
            """
            # convert square to blue
            #blue_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # resize frame
            frame = cv2.resize(frame, (len(frame[0]) // 2, len(frame) // 2))
            mid_y = len(frame) // 2
            mid_x = len(frame[0]) // 2
            topLeft = (mid_x - 50, mid_y - 49)
            bottomRight = (mid_x + 49, mid_y + 50)
            GREEN = (0, 255, 0)
            frame = cv2.rectangle(frame, topLeft, bottomRight, GREEN)
            WHITE = (255, 255, 255)
            cv2.putText(frame, "bottle", topLeft, cv2.FONT_HERSHEY_SIMPLEX, 1, WHITE)
            imshow("Live", frame) 
            print(f"shape: {frame.shape}, dtype: {frame.dtype}, itemsize: {frame.itemsize}, nbytes: {frame.nbytes}")
            # wait for key to be pressed to terminate
            if (waitKey(5) >= 0):
                cap.release()
                break
    except Exception:
        cap.release()
    finally:
        cap.release()

if __name__ == "__main__":
    print("hello world")
    main()