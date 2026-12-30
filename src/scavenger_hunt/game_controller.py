from scavenger_hunt.ui.menu import Menu
from scavenger_hunt.ui.gameplay import Gameplay
from scavenger_hunt.ui.results import Results
from scavenger_hunt.game.game import CONFIDENCE_THRESHOLD, Game, GameState
from tkinter import ttk, messagebox
import tkinter as tk
import time
import math
from scavenger_hunt.ai.inference_worker import InferenceWorker
from scavenger_hunt.camera.camera_service import CameraService
from scavenger_hunt.camera.frame_buffer import FrameBuffer
from torch import Tensor
import cv2

class GameController():
    def __init__(
            self, window: tk.Tk, game: Game, frame_buffer: FrameBuffer, 
            camera_service: CameraService, inference: InferenceWorker):
        self.window = window
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
        self.menu = Menu(window, self.start_game)
        self.gameplay = Gameplay(window, self.skip_target)
        self.results = Results(window, self.start_game)
        self.current_screen = None
        self.game = game
        self.detection_active = False
        self.frame_buffer = frame_buffer
        self.camera_service = camera_service
        self.inference = inference
        self.latest_frame_id = 0
        self.last_processed_prediction_id = 0
        #self.window.bind("<KeyPress-d>", self._start_detection)
        #self.window.bind("<KeyRelease-d>", self._stop_detection)

    def show_screen(self, screen: ttk.Frame):
        if self.current_screen:
            self.current_screen.pack_forget()
        self.current_screen = screen
        self.current_screen.pack(fill="both", expand=True)

    def start_game(self) -> None:
        self.game.start_game(time.monotonic())
        self.show_screen(self.gameplay)
        self.latest_frame_id = 0
        self.last_processed_prediction_id = 0
        self.frame_buffer.reset()
        self.inference.reset()
        self.camera_service.start()
        self.inference.start()
        self._tick()

    def skip_target(self) -> None:
        self.game.skip_target()

    def end_game(self, won: bool) -> None:
        self._stop_workers()
        self.results.show_result(won)
        self.show_screen(self.results)

    # Refresh gameplay UI to update based on state of game
    def _refresh_gameplay(self, now: float) -> None:
        self.gameplay.update_level(self.game.level)
        self.gameplay.update_target(self.game.target)
        self.gameplay.update_timer(math.ceil(self.game.remaining_time(now)))
        self.gameplay.update_skip(self.game.skip_available)

    # Refresh the gameplay UI to update based on if it is a transition state
    def _refresh_transition(self, now: float) -> None:
        self.gameplay.show_level_complete()
        self.gameplay.update_timer(math.ceil(self.game.remaining_transition_time(now)))

    # Game tick that displays UI based on state
    def _tick(self) -> None:
        # check for errors in workers
        err1, err2 = self._check_worker_errors()
        if self._handle_error(err1, err2):
            return
        # update the time of the game
        now = time.monotonic()
        self.game.update(now)
        latest_prediction = self.inference.get_latest_prediction() # get the latest prediction
        # Based on game state, display certain UI
        if self.game.state in (GameState.PLAYING, GameState.LEVEL_COMPLETE):
            self._refresh_camera(latest_prediction)
        if self.game.state is GameState.PLAYING:
            self._process_detection(latest_prediction, now)
        if self.game.state is GameState.PLAYING:
            self._refresh_gameplay(now)
            self.window.after(50, self._tick)
        elif self.game.state is GameState.LEVEL_COMPLETE:
            self._refresh_transition(now)
            self.window.after(50, self._tick)
        elif self.game.state is GameState.WIN:
            self.end_game(True)
        elif self.game.state is GameState.LOSS:
            self.end_game(False)

    # simulating object detection for testing
    def _start_detection(self, event: tk.Event):
        self.detection_active = True

    def _stop_detection(self, event: tk.Event):
        self.detection_active = False

    def _simulate_detection(self, now: float) -> None:
        if self.detection_active:
            self.game.process_detection(self.game.target, 0.95, now, self.game.target_generation)
        else:
            self.game.process_detection(None, 0.0, now, self.game.target_generation)

    # every tick will attempt to process detection based on game state and give prediction
    def _process_detection(self, latest_prediction: tuple[list[dict[str, Tensor | list[str]]], int] | None, now: float) -> None:
        if latest_prediction is None:
            return
        prediction, prediction_frame_id = latest_prediction
        if prediction_frame_id <= self.last_processed_prediction_id: # ensure same predictions aren't repeatedly drawn
            return
        label, confidence = self._match_target(prediction[0])
        self.last_processed_prediction_id = prediction_frame_id
        self.game.process_detection(label, confidence, now, self.game.target_generation)

    # stop all working threads
    def _stop_workers(self) -> None:
        self.camera_service.stop()
        self.frame_buffer.stop()
        self.inference.stop()

    # handle closing workers
    def _on_close(self) -> None:
        self._stop_workers()
        self.window.destroy()

    # check if worker error per tick
    def _check_worker_errors(self) -> tuple[Exception | None, Exception | None]:
        camera_service_err: Exception | None = self.camera_service.error
        inference_err: Exception | None = self.inference.error
        return (camera_service_err, inference_err)

    # display frames on tkinter
    def _refresh_camera(self, latest_prediction):
        frame, frame_id = self.frame_buffer.get_latest() # receive the latest frame
        if frame is not None and frame_id != self.latest_frame_id:
            frame_copy = frame.copy() # copy the frame so you don't mess up the same reference that inferencing is working on
            # Get the prediction and draw it on the frame_copy to prepare for rendering
            if latest_prediction is not None:
                prediction, prediction_frame_id = latest_prediction
                BOX_COLOR = (0, 255, 0)
                FONT_COLOR = (0, 0, 255)
                for pred in prediction:
                    for label, box, confidence in zip(pred["labels"], pred["boxes"], pred["scores"]):
                        topLeft, bottomRight = (int(box[0]), int(box[1])), (int(box[2]), int(box[3]))
                        text = f"label: {label}, confidence: {confidence:.2%}"
                        frame_copy = cv2.rectangle(frame_copy, topLeft, bottomRight, BOX_COLOR)
                        frame_copy = cv2.putText(frame_copy, text, topLeft, cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1, FONT_COLOR)
                # update the frame with the drawn on predictions
                self.gameplay.update_frame(frame_copy)
            else:
                self.gameplay.update_frame(frame)
            # update the frame id with the latest frame's id
            self.latest_frame_id = frame_id

    # ensure a match was made based on prediction and game
    def _match_target(self, latest_prediction: dict[str, Tensor | list[str]]) -> tuple[str | None, float]:
        target = self.game.target
        maxConfidence = 0.0
        for label, confidence in zip(latest_prediction["labels"], latest_prediction["scores"]):
            if label == target:
                # Compare in the tensor's precision before converting the boundary to Python.
                score = CONFIDENCE_THRESHOLD if confidence == CONFIDENCE_THRESHOLD else confidence.item()
                maxConfidence = max(maxConfidence, score)
        if maxConfidence == 0.0:
            return (None, 0.0)
        return (target, maxConfidence)

    def _handle_error(self, err1: Exception | None, err2: Exception | None) -> bool:
        if err1 or err2:
            self._stop_workers()
            messagebox.showerror(f"Error in camera service and inference", f"camera service: {err1}, inference: {err2}")
            self.show_screen(self.menu)
            return True
        return False

